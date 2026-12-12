package com.example.modid.shots;

import net.minecraftforge.fml.common.Mod;

// Dev-only screenshot harness (run with ./gradlew runScreenshots). Only acts when -D<modid>.screenshots=true,
// which the screenshots run sets. Build the scene and call Screenshot.grab(...) from client tick events here.
@Mod("modid_shots")
public final class ScreenshotsMod {
    public ScreenshotsMod() {
        if (!Boolean.getBoolean("modid.screenshots")) {
            return;
        }
        // Register client event listeners here.
    }
}
