package com.nort8985.imm_ptl_port.compat;

/**
 * Bridge to the Iris API. Only touched when Iris is detected, and every call is guarded
 * by a {@link Throwable} catch at the call site, so a changed Iris API degrades to
 * "shaders off" instead of crashing the client.
 */
final class IrisApiQuery {
    private IrisApiQuery() {
    }

    static boolean shadersEnabled() {
        try {
            Class<?> api = Class.forName("net.irisshaders.iris.api.v0.IrisApi");
            Object instance = api.getMethod("getInstance").invoke(null);
            Object result = api.getMethod("isShaderPackInUse").invoke(instance);
            return result instanceof Boolean b && b;
        } catch (Throwable t) {
            return false;
        }
    }
}
