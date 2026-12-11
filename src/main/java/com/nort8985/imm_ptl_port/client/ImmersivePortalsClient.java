package com.nort8985.imm_ptl_port.client;

import com.nort8985.imm_ptl_port.ImmersivePortalsCompact;
import com.nort8985.imm_ptl_port.compat.ModCompat;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;

/**
 * Client entrypoint.
 *
 * <p>Registers the render-state guard on the world lifecycle. Nothing here requires Sodium,
 * Iris or Distant Horizons; when they are absent the corresponding integrations simply stay
 * inactive.</p>
 */
public class ImmersivePortalsClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        ModCompat.logEnvironment();

        // Leaving a world is where leaked portal state used to poison the next session.
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> {
            ImmersivePortalsCompact.LOGGER.debug("render state before disconnect: {}", RenderStateGuard.describeState());
            RenderStateGuard.resetAfterWorldUnload("disconnect");
        });

        // Joining again: make sure we start from a known-good state as well.
        ClientPlayConnectionEvents.JOIN.register((handler, sender, client) ->
            RenderStateGuard.resetAfterWorldUnload("join")
        );

        ImmersivePortalsCompact.LOGGER.info("Immersive Portals Compact client init");
    }
}
