/* What the user opens: <app>/Contents/MacOS/AstroStudio. It runs the app's own Python inside this process, so that the Dock, the menu
   bar and the permission questions of macOS show Astro Studio and not "python3". Built by setup/build_mac.py. */
#include <Python.h>
#include <libgen.h>
#include <limits.h>
#include <mach-o/dyld.h>
#include <stdlib.h>

int main(int argc, char **argv)
{
    char raw[PATH_MAX], real[PATH_MAX], root[PATH_MAX], home[PATH_MAX], exe[PATH_MAX];
    uint32_t n = sizeof raw;
    if (_NSGetExecutablePath(raw, &n) || !realpath(raw, real)) return 1;
    snprintf(root, sizeof root, "%s", dirname(real));            /* .../Contents/MacOS */
    snprintf(home, sizeof home, "%s/../Resources/python", root);
    if (!realpath(home, raw)) return 1;
    snprintf(home, sizeof home, "%s", raw);
    snprintf(exe, sizeof exe, "%s/bin/python3.12", home);        /* sys.executable: the window starts the engine with it */

    /* nothing of the user's own Python gets in, here or in the engine; and nothing is written into the app: that would break its signature */
    unsetenv("PYTHONPATH"); unsetenv("PYTHONHOME"); unsetenv("PYTHONSTARTUP");
    setenv("PYTHONNOUSERSITE", "1", 1); setenv("PYTHONSAFEPATH", "1", 1);
    setenv("PYTHONDONTWRITEBYTECODE", "1", 1); setenv("PYTHONUTF8", "1", 1);

    char **args = calloc(argc + 2, sizeof *args);
    if (!args) return 1;
    args[0] = "AstroStudio"; args[1] = "gui";
    for (int i = 1; i < argc; i++) args[i + 1] = argv[i];

    PyConfig c;
    PyConfig_InitPythonConfig(&c);
    c.parse_argv = 0;
    PyStatus s = PyConfig_SetBytesString(&c, &c.home, home);
    if (!PyStatus_Exception(s)) s = PyConfig_SetBytesString(&c, &c.program_name, exe);
    if (!PyStatus_Exception(s)) s = PyConfig_SetBytesString(&c, &c.executable, exe);
    if (!PyStatus_Exception(s)) s = PyConfig_SetString(&c, &c.run_module, L"astrostudio");
    if (!PyStatus_Exception(s)) s = PyConfig_SetBytesArgv(&c, argc + 1, args);
    if (!PyStatus_Exception(s)) s = Py_InitializeFromConfig(&c);
    PyConfig_Clear(&c);
    if (PyStatus_Exception(s)) Py_ExitStatusException(s);
    return Py_RunMain();
}
