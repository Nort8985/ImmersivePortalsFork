package com.nort8985.imm_ptl_port.client;

import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.systems.RenderPass;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.textures.GpuTexture;
import net.minecraft.client.Minecraft;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;

/**
 * Guards the Blaze3D state that an Immersive Portals style renderer has to manipulate.
 *
 * <p>Watch-the-portal rendering means: buffer a projection matrix, open render passes into
 * an off-screen {@link RenderTarget}, draw a second world, then unwind everything. If any of
 * those steps is skipped - typically when a portal is on screen at the moment the player
 * leaves the world - the state survives into the next world and the vanilla GUI ends up
 * drawing into a dead target. That is exactly the "no HUD / no chat / no pause menu after
 * re-entering a world" failure this class exists to prevent.</p>
 *
 * <p>Contract: every method is safe to call on any thread and never throws; a failure is
 * reported once and the vanilla state is left untouched.</p>
 */
public final class RenderStateGuard {
    private static final Logger LOGGER = LoggerFactory.getLogger("ImmersivePortals-Compact/RenderState");

    /** Render passes opened by portal rendering that have not been closed yet. */
    private static final List<RenderPass> OPEN_PASSES = new ArrayList<>();
    /** Off-screen targets owned by portal rendering. */
    private static final List<RenderTarget> OWNED_TARGETS = new ArrayList<>();

    private static int projectionBackups;
    private static int nestedWorldDepth;
    private static boolean reportedPassLeak;

    private RenderStateGuard() {
    }

    // ------------------------------------------------------------------ scopes

    /**
     * Called before rendering a world behind a portal. Must be paired with
     * {@link #endNestedWorld()} in a finally block.
     */
    public static void beginNestedWorld() {
        try {
            RenderSystem.assertOnRenderThread();
            RenderSystem.backupProjectionMatrix();
            projectionBackups++;
            nestedWorldDepth++;
        } catch (Throwable t) {
            LOGGER.warn("beginNestedWorld failed", t);
        }
    }

    /** Ends a nested world render; restores the projection matrix that was backed up. */
    public static void endNestedWorld() {
        try {
            if (projectionBackups > 0) {
                RenderSystem.restoreProjectionMatrix();
                projectionBackups--;
            }
            if (nestedWorldDepth > 0) {
                nestedWorldDepth--;
            }
        } catch (Throwable t) {
            LOGGER.warn("endNestedWorld failed", t);
        }
    }

    /** Registers a render pass owned by portal code so a leak can be closed later. */
    public static void trackPass(RenderPass pass) {
        if (pass != null) {
            OPEN_PASSES.add(pass);
        }
    }

    /** Marks a tracked pass as properly closed. */
    public static void releasePass(RenderPass pass) {
        OPEN_PASSES.remove(pass);
    }

    /** Registers an off-screen target that must be destroyed when the world goes away. */
    public static void trackTarget(RenderTarget target) {
        if (target != null) {
            OWNED_TARGETS.add(target);
        }
    }

    public static void releaseTarget(RenderTarget target) {
        OWNED_TARGETS.remove(target);
    }

    // ------------------------------------------------------------- world switch

    /**
     * Full reset, called when leaving a world and again when the next world finishes loading.
     *
     * <p>Steps: close passes we opened but never closed, drop every projection backup, destroy
     * each off-screen target we allocated, and verify that the vanilla main render target is
     * still usable. If vanilla's target was somehow closed, it is rebuilt, which restores the
     * GUI instead of leaving a black screen.</p>
     */
    public static void resetAfterWorldUnload(String reason) {
        int closedPasses = 0;
        for (RenderPass pass : new ArrayList<>(OPEN_PASSES)) {
            try {
                pass.close();
                closedPasses++;
            } catch (Throwable ignored) {
                // a pass that cannot be closed is dropped anyway; the GPU side is already gone
            }
        }
        OPEN_PASSES.clear();
        if (closedPasses > 0 && !reportedPassLeak) {
            reportedPassLeak = true;
            LOGGER.warn("Closed {} leaked render pass(es) during world unload ({})", closedPasses, reason);
        }

        for (RenderTarget target : new ArrayList<>(OWNED_TARGETS)) {
            destroyTarget(target);
        }
        OWNED_TARGETS.clear();

        while (projectionBackups > 0) {
            try {
                RenderSystem.restoreProjectionMatrix();
            } catch (Throwable ignored) {
            }
            projectionBackups--;
        }
        nestedWorldDepth = 0;

        repairMainRenderTarget(reason);
        LOGGER.debug("Render state reset after world unload ({})", reason);
    }

    /**
     * Verifies the vanilla main target. A closed colour/depth texture here is the signature of
     * the GUI-loss bug, so it is rebuilt in place rather than left broken.
     */
    private static void repairMainRenderTarget(String reason) {
        try {
            Minecraft client = Minecraft.getInstance();
            RenderTarget main = client.getMainRenderTarget();
            if (main == null) {
                LOGGER.error("Main render target is null after {} - the GUI cannot be drawn", reason);
                return;
            }
            GpuTexture color = main.getColorTexture();
            GpuTexture depth = main.getDepthTexture();
            boolean colorDead = color == null || color.isClosed();
            boolean depthDead = depth == null || depth.isClosed();
            if (colorDead || depthDead) {
                LOGGER.warn(
                    "Main render target has closed attachments after {} (color={}, depth={}); rebuilding",
                    reason, colorDead, depthDead
                );
                main.resize(main.width, main.height);
            }
        } catch (Throwable t) {
            LOGGER.warn("Could not verify the main render target after {}", reason, t);
        }
    }

    private static void destroyTarget(RenderTarget target) {
        try {
            GpuTexture color = target.getColorTexture();
            if (color != null && !color.isClosed()) {
                color.close();
            }
        } catch (Throwable ignored) {
        }
        try {
            GpuTexture depth = target.getDepthTexture();
            if (depth != null && !depth.isClosed()) {
                depth.close();
            }
        } catch (Throwable ignored) {
        }
    }

    // ------------------------------------------------------------------- state

    /** Diagnostic snapshot for bug reports. */
    public static String describeState() {
        return "nestedWorldDepth=" + nestedWorldDepth
            + " projectionBackups=" + projectionBackups
            + " openPasses=" + OPEN_PASSES.size()
            + " ownedTargets=" + OWNED_TARGETS.size();
    }

    public static int openPassCount() {
        return OPEN_PASSES.size();
    }

    public static int nestedWorldDepth() {
        return nestedWorldDepth;
    }
}
