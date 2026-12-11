package com.nort8985.imm_ptl_port;

import net.fabricmc.api.ModInitializer;
import net.minecraft.resources.ResourceLocation;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Common entrypoint of the Immersive Portals - Sodium/Iris/DH Compact Fork.
 */
public class ImmersivePortalsCompact implements ModInitializer {
    public static final String MOD_ID = "imm_ptl_compact";
    public static final Logger LOGGER = LoggerFactory.getLogger("ImmersivePortals-Compact");

    public static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(MOD_ID, path);
    }

    @Override
    public void onInitialize() {
        LOGGER.info("Immersive Portals Compact (Fabric 1.21.11) common init");
    }
}
