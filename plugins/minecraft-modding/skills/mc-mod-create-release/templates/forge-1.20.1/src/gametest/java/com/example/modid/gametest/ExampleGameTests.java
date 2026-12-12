package com.example.modid.gametest;

import com.example.modid.ExampleMod;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.level.block.Blocks;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

// Dev-only: lives in src/gametest, never in the release jar. Run with ./gradlew runGameTestServer.
// Templates resolve to <modid>:<name> (because of @PrefixGameTestTemplate(false)), i.e.
// src/gametest/resources/data/<modid>/structures/<name>.nbt. "empty" is an 8x4x8 air structure (from crafty-storage-bus) shipped with the template.
@GameTestHolder(ExampleMod.MOD_ID)
@PrefixGameTestTemplate(false)
public final class ExampleGameTests {
    private ExampleGameTests() {
    }

    @GameTest(template = "empty")
    public static void placesABlock(GameTestHelper helper) {
        BlockPos pos = new BlockPos(1, 1, 1);
        helper.setBlock(pos, Blocks.STONE);
        helper.succeedWhen(() -> helper.assertBlockPresent(Blocks.STONE, pos));
    }
}
