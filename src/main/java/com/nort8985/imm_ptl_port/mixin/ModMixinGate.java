package com.nort8985.imm_ptl_port.mixin;

import com.nort8985.imm_ptl_port.compat.ModCompat;
import org.objectweb.asm.tree.ClassNode;
import org.spongepowered.asm.mixin.extensibility.IMixinConfigPlugin;
import org.spongepowered.asm.mixin.extensibility.IMixinInfo;

import java.util.List;
import java.util.Set;

/**
 * Conditional mixin registration.
 *
 * <p>Mixin configs are split per integration. A mixin that patches a third-party mod is
 * only applied when that mod is loaded; this is what makes Sodium / Iris / Distant Horizons
 * support optional without shipping three separate jars.</p>
 */
public class ModMixinGate implements IMixinConfigPlugin {
    private static final String SODIUM_PKG = "com.nort8985.imm_ptl_port.mixin.sodium.";
    private static final String IRIS_PKG = "com.nort8985.imm_ptl_port.mixin.iris.";
    private static final String DH_PKG = "com.nort8985.imm_ptl_port.mixin.distanthorizons.";

    @Override
    public void onLoad(String mixinPackage) {
    }

    @Override
    public String getRefMapperConfig() {
        return null;
    }

    @Override
    public boolean shouldApplyMixin(String targetClassName, String mixinClassName) {
        if (mixinClassName.startsWith(SODIUM_PKG)) {
            return ModCompat.sodiumPresent();
        }
        if (mixinClassName.startsWith(IRIS_PKG)) {
            return ModCompat.irisPresent();
        }
        if (mixinClassName.startsWith(DH_PKG)) {
            return ModCompat.distantHorizonsPresent();
        }
        return true;
    }

    @Override
    public void acceptTargets(Set<String> myTargets, Set<String> otherTargets) {
    }

    @Override
    public List<String> getMixins() {
        return null;
    }

    @Override
    public void preApply(String targetClassName, ClassNode targetClass, String mixinClassName, IMixinInfo mixinInfo) {
    }

    @Override
    public void postApply(String targetClassName, ClassNode targetClass, String mixinClassName, IMixinInfo mixinInfo) {
    }
}
