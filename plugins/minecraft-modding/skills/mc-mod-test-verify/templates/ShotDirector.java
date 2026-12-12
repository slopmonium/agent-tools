package com.example.mymod.shots; // TODO: your package, under src/screenshots/java

import com.mojang.logging.LogUtils;
import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.gui.screens.inventory.ContainerScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.inventory.ClickType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.fml.common.Mod;
import org.lwjgl.glfw.GLFW;
import org.lwjgl.glfw.GLFWNativeX11;
import org.slf4j.Logger;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;

/**
 * Dev-only screenshot director (Forge 1.20.1, official mappings). Lives in its own source set and its own mod
 * ({@code mymod_shots}), so it is never in the release jar. It does nothing unless started with
 * {@code -Dmymod.shots=true} (the {@code runScreenshots} Gradle run sets it).
 *
 * <p>A queue of steps runs on the client tick. Each step waits at least {@code minDelayMs} after the previous
 * one, then runs; a step returning {@code false} is retried next tick. A throwing step is logged and skipped.
 * Log markers to grep: {@code [shots] CHECK PASS|FAIL}, {@code [shots] Saved screenshot}, {@code [shots] SUMMARY}.
 *
 * <p>Screenshots go to {@code <gameDirectory>/screenshots/} (with the run below: {@code run-screenshots/screenshots}).
 *
 * <p>NeoForge 26.x (seen in a real 26.3 session; other details unverified):
 * <ul>
 *   <li>Subscribe with {@code @EventBusSubscriber(modid = ..., value = Dist.CLIENT)} and a static
 *       {@code @SubscribeEvent void tick(ClientTickEvent.Post e)} (package {@code net.neoforged.neoforge.client.event});
 *       there is no phase check. Use {@code net.neoforged.*} imports instead of {@code net.minecraftforge.*}.</li>
 *   <li>The current screen moved: {@code mc.gui.screen()} instead of {@code mc.screen}.</li>
 *   <li>{@code new LevelSettings(name, GameType.CREATIVE, LevelSettings.DifficultySettings.DEFAULT, true,
 *       WorldDataConfiguration.DEFAULT)} and {@code createFreshLevel(folder, settings, new WorldOptions(seed, false,
 *       false), WorldPresets::createNormalWorldDimensions, mc.gui.screen())} (extra last argument).</li>
 *   <li>The window is SDL3-based (GLFW helpers such as {@link #moveMouseX11} need porting; unverified how).
 *       Screenshot, MouseHandler and toast APIs were not checked on 26.x.</li>
 * </ul>
 */
@Mod(ShotDirector.MOD_ID)
public final class ShotDirector {
    public static final String MOD_ID = "mymod_shots"; // TODO: must match src/screenshots/resources/META-INF/mods.toml
    private static final String ENABLE_PROPERTY = "mymod.shots"; // TODO
    private static final Logger LOG = LogUtils.getLogger();
    private static final String WORLD = "shots_world";
    private static final long SEED = 8675309L; // fixed seed: same terrain every run, so camera angles stay valid
    private static final boolean FLAT = false;  // true: superflat world (surface at y = -60), no terrain surprises

    private final Deque<Step> steps = new ArrayDeque<>();
    private long stepStarted = -1;
    private int passed;
    private int failed;

    /** Scene anchor (where the player stands), set by buildScene. */
    private BlockPos anchor;

    public ShotDirector() {
        if (!Boolean.getBoolean(ENABLE_PROPERTY)) {
            return;
        }
        MinecraftForge.EVENT_BUS.addListener(this::onClientTick);
        plan();
    }

    // ---- the plan: edit this ---------------------------------------------------------------------------------

    private void plan() {
        Minecraft mc = Minecraft.getInstance();
        step("options", 0, () -> {
            mc.options.pauseOnLostFocus = false; // Xvfb has no focus; without this the game pauses
            mc.options.bobView().set(false);
        });
        waitUntil("title screen", 1000, () -> mc.screen instanceof TitleScreen);
        step("create world", 500, this::createWorld);
        waitUntil("joined world", 1000, () -> mc.level != null && mc.player != null && mc.screen == null
                && mc.getSingleplayerServer() != null);
        step("build scene", 4000, () -> onServer(this::buildScene));
        step("aim at chest", 3000, () -> teleport(anchor, 0.0F, 25.0F));
        // Toasts ("recipe unlocked", tutorial) cover the corner of the first shots; wait them out, then clear.
        step("clear toasts", 10000, () -> mc.getToasts().clear());
        step("shot: scene", 1500, () -> shot("01_scene.png"));

        // Interact through the real client path, as a player would.
        step("open chest", 500, () -> useItemOn(anchor.south(3), Direction.NORTH));
        check("chest screen opens", 5000, () -> mc.screen instanceof ContainerScreen);
        step("hover first slot", 500, () -> hoverSlot(0));
        step("shot: chest", 1500, () -> shot("02_chest_open.png"));
        step("take diamonds", 300, () -> clickSlot(0, ClickType.QUICK_MOVE));
        check("diamonds moved to the player", 5000, () -> mc.player.getInventory().countItem(Items.DIAMOND) == 5);
        step("close", 300, () -> mc.player.closeContainer());

        step("fly up", 300, () -> teleport(anchor.offset(0, 15, -10), 0.0F, 40.0F));
        step("shot: overview", 6000, () -> shot("03_overview.png")); // far chunks need time to render
        step("summary", 0, () -> LOG.info("[shots] SUMMARY checks passed={} failed={}", passed, failed));
        step("quit", 1500, mc::stop);
    }

    /** Runs on the server thread (see onServer). Put scene blocks, block entities and inventories here. */
    private void buildScene(ServerPlayer player) {
        ServerLevel level = player.serverLevel();
        level.setDayTime(6000);
        level.setWeatherParameters(100000, 0, false, false);
        anchor = surface(level, player.getBlockX(), player.getBlockZ());

        // Clear a viewing area so trees or hills don't block the shot.
        for (int x = -4; x <= 4; x++) {
            for (int z = 0; z <= 6; z++) {
                BlockPos ground = surface(level, anchor.getX() + x, anchor.getZ() + z);
                for (int y = 0; y < 6; y++) {
                    level.setBlock(ground.above(y), Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL);
                }
            }
        }
        BlockPos chest = anchor.south(3);
        level.setBlock(chest.below(), Blocks.STONE.defaultBlockState(), Block.UPDATE_ALL);
        level.setBlock(chest, Blocks.CHEST.defaultBlockState(), Block.UPDATE_ALL);
        if (level.getBlockEntity(chest) instanceof ChestBlockEntity be) {
            be.setItem(0, new ItemStack(Items.DIAMOND, 5));
        }
        // TODO: place your mod's blocks, e.g. ForgeRegistries.BLOCKS.getValue(new ResourceLocation("mymod", "thing"))

        player.getInventory().setItem(0, new ItemStack(Items.STICK)); // TODO: your item
        player.getInventory().selected = 0;
        player.getAbilities().flying = true;
        player.onUpdateAbilities();
        LOG.info("[shots] scene anchor {}", anchor);
    }

    // ---- step queue ------------------------------------------------------------------------------------------

    private record Step(String name, long minDelayMs, BooleanSupplier action) {
    }

    private void step(String name, long minDelayMs, Runnable action) {
        steps.add(new Step(name, minDelayMs, () -> {
            action.run();
            return true;
        }));
    }

    private void waitUntil(String name, long minDelayMs, BooleanSupplier condition) {
        steps.add(new Step(name, minDelayMs, condition));
    }

    /** Waits until {@code condition} holds or {@code timeoutMs} passes, then logs PASS/FAIL. Prefer this to sleeps. */
    private void check(String name, long timeoutMs, BooleanSupplier condition) {
        long[] start = {-1};
        steps.add(new Step("check: " + name, 0, () -> {
            long now = Util.getMillis();
            if (start[0] < 0) {
                start[0] = now;
            }
            boolean ok;
            try {
                ok = condition.getAsBoolean();
            } catch (RuntimeException e) {
                ok = false;
            }
            if (!ok && now - start[0] < timeoutMs) {
                return false;
            }
            verify(name + " (" + (now - start[0]) + " ms)", ok);
            return true;
        }));
    }

    private void verify(String name, boolean ok) {
        if (ok) {
            passed++;
        } else {
            failed++;
        }
        LOG.info("[shots] CHECK {}: {}", ok ? "PASS" : "FAIL", name);
    }

    private void onClientTick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END || steps.isEmpty()) {
            return;
        }
        long now = Util.getMillis();
        if (stepStarted < 0) {
            stepStarted = now;
        }
        Step current = steps.peek();
        if (now - stepStarted < current.minDelayMs()) {
            return;
        }
        boolean done;
        try {
            done = current.action().getAsBoolean();
        } catch (Throwable t) {
            LOG.error("[shots] step '{}' failed", current.name(), t);
            done = true;
        }
        if (done) {
            LOG.info("[shots] completed step '{}'", current.name());
            steps.poll();
            stepStarted = -1;
        }
    }

    // ---- world and camera ------------------------------------------------------------------------------------

    private void createWorld() {
        Minecraft mc = Minecraft.getInstance();
        // createFreshLevel reuses an existing folder's chunks, which would keep the previous run's scene.
        Path old = mc.gameDirectory.toPath().resolve("saves").resolve(WORLD);
        try {
            if (Files.exists(old)) {
                org.apache.commons.io.FileUtils.deleteDirectory(old.toFile());
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        GameRules rules = new GameRules();
        rules.getRule(GameRules.RULE_DAYLIGHT).set(false, null);
        rules.getRule(GameRules.RULE_WEATHER_CYCLE).set(false, null);
        rules.getRule(GameRules.RULE_DOMOBSPAWNING).set(false, null);
        LevelSettings settings = new LevelSettings(WORLD, GameType.CREATIVE, false, Difficulty.PEACEFUL, true,
                rules, WorldDataConfiguration.DEFAULT);
        if (FLAT) {
            mc.createWorldOpenFlows().createFreshLevel(WORLD, settings, new WorldOptions(SEED, false, false),
                    registries -> registries.registryOrThrow(Registries.WORLD_PRESET)
                            .getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions());
        } else {
            mc.createWorldOpenFlows().createFreshLevel(WORLD, settings, new WorldOptions(SEED, false, false),
                    WorldPresets::createNormalWorldDimensions);
        }
    }

    /** Runs {@code action} on the integrated server thread with the (only) player, and waits for it. */
    private void onServer(Consumer<ServerPlayer> action) {
        MinecraftServer server = Minecraft.getInstance().getSingleplayerServer();
        server.executeBlocking(() -> action.accept(server.getPlayerList().getPlayers().get(0)));
    }

    /** First free block above the terrain at x/z (loads the chunk). Server thread only. */
    private static BlockPos surface(ServerLevel level, int x, int z) {
        level.getChunk(x >> 4, z >> 4);
        return new BlockPos(x, level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z), z);
    }

    /** Moves the player (feet at {@code pos}) and sets the camera on both sides so the next frame matches. */
    private void teleport(BlockPos pos, float yaw, float pitch) {
        onServer(p -> p.teleportTo(p.serverLevel(), pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, yaw, pitch));
        look(yaw, pitch);
    }

    /** Camera placed at {@code eye}, looking at {@code target}; keeps the player flying so it doesn't fall away. */
    private void lookFrom(Vec3 eye, Vec3 target) {
        Vec3 d = target.subtract(eye);
        float yaw = (float) Math.toDegrees(Math.atan2(-d.x, d.z));
        float pitch = (float) -Math.toDegrees(Math.atan2(d.y, Math.sqrt(d.x * d.x + d.z * d.z)));
        onServer(p -> {
            p.getAbilities().mayfly = true;
            p.getAbilities().flying = true;
            p.onUpdateAbilities();
            p.setDeltaMovement(Vec3.ZERO);
            p.teleportTo(p.serverLevel(), eye.x, eye.y - p.getEyeHeight(), eye.z, yaw, pitch);
        });
        look(yaw, pitch);
    }

    /** Turns the camera (from where the player stands) toward {@code target}. */
    private void aimAt(Vec3 target) {
        Vec3 d = target.subtract(Minecraft.getInstance().player.getEyePosition());
        look((float) Math.toDegrees(Math.atan2(-d.x, d.z)),
                (float) -Math.toDegrees(Math.atan2(d.y, Math.sqrt(d.x * d.x + d.z * d.z))));
    }

    private static void look(float yaw, float pitch) {
        var p = Minecraft.getInstance().player;
        p.setYRot(yaw);
        p.setXRot(pitch);
        p.yRotO = yaw;
        p.xRotO = pitch;
    }

    // ---- interaction through the real client path ------------------------------------------------------------

    /** Right-clicks the centre of {@code face} of the block at {@code pos} with the main hand. */
    private void useItemOn(BlockPos pos, Direction face) {
        Minecraft mc = Minecraft.getInstance();
        Vec3 hit = Vec3.atCenterOf(pos).add(Vec3.atLowerCornerOf(face.getNormal()).scale(0.5));
        InteractionResult result = mc.gameMode.useItemOn(mc.player, InteractionHand.MAIN_HAND,
                new BlockHitResult(hit, face, pos, false));
        if (result.shouldSwing()) {
            mc.player.swing(InteractionHand.MAIN_HAND);
        }
        LOG.info("[shots] useItemOn {} {}: {}", pos, face, result);
    }

    /** Clicks a slot of the open container menu (slot index in the menu, not the inventory). */
    private void clickSlot(int slot, ClickType type) {
        Minecraft mc = Minecraft.getInstance();
        mc.gameMode.handleInventoryMouseClick(mc.player.containerMenu.containerId, slot, 0, type, mc.player);
    }

    /** Hovers a slot of the open container screen (for tooltips). */
    private void hoverSlot(int slot) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.screen instanceof net.minecraft.client.gui.screens.inventory.AbstractContainerScreen<?> screen) {
            var s = screen.getMenu().getSlot(slot);
            moveMouseGui(screen.getGuiLeft() + s.x + 8, screen.getGuiTop() + s.y + 8);
        }
    }

    /** Moves the mouse to GUI-scaled coordinates: sets the game's own cursor and the X pointer. */
    private void moveMouseGui(double guiX, double guiY) {
        double scale = Minecraft.getInstance().getWindow().getGuiScale();
        setMouse(Minecraft.getInstance().mouseHandler, guiX * scale, guiY * scale);
        moveMouseX11(guiX * scale, guiY * scale);
    }

    /** What the game reads for hover/tooltips. Reflection on dev (official) names: dev runs only. */
    private static void setMouse(MouseHandler handler, double x, double y) {
        try {
            Field fx = MouseHandler.class.getDeclaredField("xpos");
            Field fy = MouseHandler.class.getDeclaredField("ypos");
            fx.setAccessible(true);
            fy.setAccessible(true);
            fx.setDouble(handler, x);
            fy.setDouble(handler, y);
        } catch (ReflectiveOperationException e) {
            LOG.warn("[shots] could not move mouse", e);
        }
    }

    /** GLFW cursor warps don't reach the game under Xvfb; move the real X pointer instead (needs xdotool). */
    private static void moveMouseX11(double windowX, double windowY) {
        long window = Minecraft.getInstance().getWindow().getWindow();
        try {
            long x11 = GLFWNativeX11.glfwGetX11Window(window);
            new ProcessBuilder("xdotool", "mousemove", "--window", Long.toString(x11),
                    Integer.toString((int) windowX), Integer.toString((int) windowY)).inheritIO().start().waitFor();
        } catch (Exception | LinkageError e) {
            GLFW.glfwSetCursorPos(window, windowX, windowY);
        }
    }

    private void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        mc.getToasts().clear();
        Screenshot.grab(mc.gameDirectory, name, mc.getMainRenderTarget(),
                message -> LOG.info("[shots] {}", message.getString()));
    }
}
