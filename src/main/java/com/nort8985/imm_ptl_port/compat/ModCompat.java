package com.nort8985.imm_ptl_port.compat;

import net.fabricmc.loader.api.FabricLoader;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Detects the optional graphics mods this fork integrates with.
 *
 * <p>Every integration in this mod is optional: Sodium, Iris and Distant Horizons are
 * never required at runtime. Mixins that patch a third-party mod are registered through
 * {@link com.nort8985.imm_ptl_port.mixin.ModMixinGate}, which asks this class whether the
 * target mod is present, so a missing mod can never break mixin application.</p>
 */
public final class ModCompat {
    private static final Logger LOGGER = LoggerFactory.getLogger("ImmersivePortals-Compact/Compat");

    public static final String SODIUM_ID = "sodium";
    public static final String IRIS_ID = "iris";
    public static final String DISTANT_HORIZONS_ID = "distanthorizons";

    private static volatile Boolean sodium;
    private static volatile Boolean iris;
    private static volatile Boolean distantHorizons;

    private ModCompat() {
    }

    private static boolean has(String modId) {
        try {
            return FabricLoader.getInstance().isModLoaded(modId);
        } catch (Throwable t) {
            // never let a broken loader state take the game down
            return false;
        }
    }

    public static boolean sodiumPresent() {
        Boolean cached = sodium;
        if (cached == null) {
            cached = has(SODIUM_ID);
            sodium = cached;
        }
        return cached;
    }

    public static boolean irisPresent() {
        Boolean cached = iris;
        if (cached == null) {
            cached = has(IRIS_ID);
            iris = cached;
        }
        return cached;
    }

    public static boolean distantHorizonsPresent() {
        Boolean cached = distantHorizons;
        if (cached == null) {
            cached = has(DISTANT_HORIZONS_ID);
            distantHorizons = cached;
        }
        return cached;
    }

    /** True when a shader pack can be active, i.e. Iris is installed and enabled. */
    public static boolean shadersActive() {
        return irisPresent() && IrisState.shadersEnabled();
    }

    public static void logEnvironment() {
        LOGGER.info(
            "Optional graphics mods: sodium={} iris={} distantHorizons={}",
            sodiumPresent(), irisPresent(), distantHorizonsPresent()
        );
    }

    /**
     * Isolated holder for the Iris shader-pack state query.
     *
     * <p>Kept in its own class so that {@link ModCompat} never links against Iris classes
     * when Iris is absent.</p>
     */
    private static final class IrisState {
        static boolean shadersEnabled() {
            try {
                return IrisApiQuery.shadersEnabled();
            } catch (Throwable t) {
                return false;
            }
        }
    }
}
