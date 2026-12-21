def classFactory(iface):
    from .plugin import DpvmPlugin
    return DpvmPlugin(iface)
