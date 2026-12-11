// The PrismGlass page in System Settings.
// The interface itself is prismglass-settings.py (PyQt6): the module starts an
// embedded Python in-process and asks the script to build its widget in the page.
#include <Python.h>
#include <dlfcn.h>

#include <KCModule>
#include <KPluginFactory>
#include <QLabel>
#include <QVBoxLayout>

namespace {

QString pyError()
{
    PyObject *type = nullptr, *value = nullptr, *tb = nullptr;
    PyErr_Fetch(&type, &value, &tb);
    QString msg = QStringLiteral("unknown error");
    if (value) {
        if (PyObject *s = PyObject_Str(value)) {
            msg = QString::fromUtf8(PyUnicode_AsUTF8(s));
            Py_DECREF(s);
        }
    }
    Py_XDECREF(type);
    Py_XDECREF(value);
    Py_XDECREF(tb);
    return msg;
}

bool ensurePython()
{
    if (Py_IsInitialized())
        return true;
    // extension modules (PyQt6) look up Python symbols in the global scope
    dlopen(PYTHON_LIBRARY_NAME, RTLD_NOW | RTLD_GLOBAL);
    PyConfig cfg;
    PyConfig_InitIsolatedConfig(&cfg);
    cfg.install_signal_handlers = 0;
    PyStatus st = Py_InitializeFromConfig(&cfg);
    PyConfig_Clear(&cfg);
    if (PyStatus_Exception(st))
        return false;
    PyEval_SaveThread(); // hold the GIL only during calls
    return true;
}

} // namespace

class PrismGlassKcm : public KCModule
{
    Q_OBJECT
public:
    PrismGlassKcm(QObject *parent, const KPluginMetaData &data)
        : KCModule(parent, data)
    {
        setButtons(KCModule::NoAdditionalButton); // the page has its own buttons
        auto *lay = new QVBoxLayout(widget());
        lay->setContentsMargins(0, 0, 0, 0);

        QString err;
        if (!ensurePython()) {
            err = QStringLiteral("could not start Python");
        } else {
            PyGILState_STATE g = PyGILState_Ensure();
            const QByteArray code = QByteArrayLiteral(
                "import importlib.util, sys\n"
                "_s = importlib.util.spec_from_file_location('prismglass_settings', '" PRISMGLASS_SETTINGS "')\n"
                "_m = importlib.util.module_from_spec(_s)\n"
                "sys.modules['prismglass_settings'] = _m\n"
                "_s.loader.exec_module(_m)\n");
            PyObject *globals = PyDict_New();
            PyDict_SetItemString(globals, "__builtins__", PyEval_GetBuiltins());
            PyObject *r = PyRun_String(code.constData(), Py_file_input, globals, globals);
            if (!r) {
                err = pyError();
            } else {
                Py_DECREF(r);
                PyObject *mod = PyDict_GetItemString(globals, "_m");
                PyObject *res = PyObject_CallMethod(mod, "embed", "K",
                                                    (unsigned long long)(quintptr)widget());
                if (!res)
                    err = pyError();
                Py_XDECREF(res);
            }
            Py_DECREF(globals);
            PyGILState_Release(g);
        }
        if (!err.isEmpty()) {
            auto *l = new QLabel(QStringLiteral("Could not open PrismGlass settings: ") + err);
            l->setWordWrap(true);
            lay->addWidget(l);
        }
    }
};

K_PLUGIN_CLASS_WITH_JSON(PrismGlassKcm, "kcm_prismglass.json")

#include "kcm_prismglass.moc"
