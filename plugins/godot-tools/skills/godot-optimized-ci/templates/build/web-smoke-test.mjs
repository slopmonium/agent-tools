// Smoke test for the web build: serves it locally, opens it in headless
// Chrome and waits for the game to start (the page removes its loading
// screen). Fails on a timeout, a page error, or an error from the engine.
//
//   node build/web-smoke-test.mjs <dir with index.html> [screenshot.png]
//
// Uses only Node (22 or later for its built-in WebSocket, or 20 with
// --experimental-websocket) and a Chrome or
// Chromium (CHROME=<path>, or google-chrome / chromium on the PATH), driven
// over the DevTools protocol.
import { spawn, execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtempSync, readFileSync, existsSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, extname, resolve, normalize, sep } from 'node:path';

const root = resolve(process.argv[2] || 'dist/web');
const shot = process.argv[3];
const TIMEOUT_MS = 90_000;
const RUN_MS = 5_000; // How long to keep watching once the game has started.

const types = {
	'.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm',
	'.pck': 'application/octet-stream', '.png': 'image/png', '.svg': 'image/svg+xml',
};
const server = createServer((req, res) => {
	const path = normalize(join(root, decodeURIComponent(new URL(req.url, 'http://x').pathname)));
	const file = path.endsWith(sep) ? join(path, 'index.html') : path;
	if (!file.startsWith(root) || !existsSync(file)) {
		res.writeHead(404).end();
		return;
	}
	res.writeHead(200, { 'Content-Type': types[extname(file)] || 'application/octet-stream' });
	res.end(readFileSync(file));
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const url = `http://127.0.0.1:${server.address().port}/`;

function findChrome() {
	if (process.env.CHROME) {
		return process.env.CHROME;
	}
	for (const name of ['google-chrome', 'chromium', 'chromium-browser']) {
		try {
			return execFileSync('which', [name]).toString().trim();
		} catch {
			// Try the next one.
		}
	}
	throw new Error('No Chrome found: set CHROME.');
}

const profile = mkdtempSync(join(tmpdir(), '@SLUG@-smoke-'));
const chrome = spawn(findChrome(), [
	'--headless=new', '--no-sandbox', '--no-first-run', '--remote-debugging-port=0',
	`--user-data-dir=${profile}`, '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
	'--window-size=1000,700', 'about:blank',
], { stdio: ['ignore', 'ignore', 'pipe'] });

const failures = [];
let finished = false;
function finish(code) {
	if (finished) {
		return;
	}
	finished = true;
	for (const f of failures) {
		console.error('FAIL: ' + f);
	}
	chrome.kill();
	server.close();
	setTimeout(() => {
		rmSync(profile, { recursive: true, force: true });
		process.exit(code);
	}, 500);
}
setTimeout(() => {
	failures.push(`the game didn't start within ${TIMEOUT_MS / 1000} s`);
	finish(1);
}, TIMEOUT_MS);

// Chrome prints its DevTools address on stderr.
const wsUrl = await new Promise((ok, fail) => {
	let err = '';
	chrome.stderr.on('data', (d) => {
		err += d;
		const m = err.match(/DevTools listening on (ws:\/\/\S+)/);
		if (m) {
			ok(m[1]);
		}
	});
	chrome.on('exit', () => fail(new Error('Chrome exited:\n' + err)));
});

const browser = new WebSocket(wsUrl);
await new Promise((ok) => browser.addEventListener('open', ok));
let nextId = 1;
const waiting = new Map();
const handlers = [];
browser.addEventListener('message', (e) => {
	const msg = JSON.parse(e.data);
	if (msg.id && waiting.has(msg.id)) {
		waiting.get(msg.id)(msg);
		waiting.delete(msg.id);
	} else if (msg.method) {
		handlers.forEach((h) => h(msg));
	}
});
function send(method, params = {}, sessionId) {
	const id = nextId++;
	browser.send(JSON.stringify({ id, method, params, sessionId }));
	return new Promise((ok, fail) => waiting.set(id, (m) => (m.error ? fail(new Error(m.error.message)) : ok(m.result))));
}

const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
const page = (method, params) => send(method, params, sessionId);

handlers.push((msg) => {
	if (msg.sessionId !== sessionId) {
		return;
	}
	if (msg.method === 'Runtime.exceptionThrown') {
		failures.push('page error: ' + (msg.params.exceptionDetails.exception?.description || msg.params.exceptionDetails.text));
	} else if (msg.method === 'Runtime.consoleAPICalled') {
		const text = msg.params.args.map((a) => a.value ?? a.description ?? '').join(' ');
		console.log(`[console.${msg.params.type}] ${text}`);
		if (/SCRIPT ERROR|^ERROR|Parse Error/m.test(text)) {
			failures.push('engine error: ' + text.split('\n')[0]);
		}
	}
});
await page('Runtime.enable');
await page('Page.enable');
await page('Page.navigate', { url });

const started = Date.now();
for (;;) {
	await new Promise((ok) => setTimeout(ok, 500));
	const { result } = await page('Runtime.evaluate', {
		// "Started" = the loading overlay is gone (a custom shell may remove #status) or hidden (the stock
		// shell sets visibility:hidden). Anything the overlay says in notice mode is an engine/loader error.
		expression: `(() => { const s = document.getElementById('status'); if (!s || getComputedStyle(s).visibility === 'hidden' || s.style.display === 'none') return 'started'; const n = document.getElementById('status-notice'); return (n && n.textContent) || 'loading'; })()`,
		returnByValue: true,
	});
	if (result.value === 'started') {
		console.log(`Started in ${((Date.now() - started) / 1000).toFixed(1)} s.`);
		break;
	}
	if (result.value !== 'loading') {
		failures.push('the page says: ' + result.value);
		break;
	}
}
if (failures.length === 0) {
	await new Promise((ok) => setTimeout(ok, RUN_MS));
	if (shot) {
		const { data } = await page('Page.captureScreenshot', { format: 'png' });
		writeFileSync(shot, Buffer.from(data, 'base64'));
	}
}
finish(failures.length ? 1 : 0);
