/* The small program inside Movent.app. It starts Python in its own process, so
   macOS sees Movent, with its own name and icon, and not "python".

   make.py fills in PYTHON_LIBRARY, PYTHON and EDITOR. */
#include <CoreFoundation/CoreFoundation.h>
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static int sorry(const char *text) {
    CFStringRef words = CFStringCreateWithCString(
        NULL, text, kCFStringEncodingUTF8);
    CFUserNotificationDisplayAlert(
        0, kCFUserNotificationStopAlertLevel, NULL, NULL, NULL,
        CFSTR("Movent can not start"), words, CFSTR("OK"), NULL, NULL, NULL);
    CFRelease(words);
    return 1;
}

int main(int argc, char **argv) {
    char *words[8] = {PYTHON, EDITOR};
    int count = 2;
    if (access(EDITOR, R_OK) || access(PYTHON, X_OK))
        return sorry("The project was moved. Run app/make.py in its new "
                     "place:\n\n" EDITOR);
    void *library = dlopen(PYTHON_LIBRARY, RTLD_NOW | RTLD_GLOBAL);
    int (*run)(int, char **) = library ? (int (*)(int, char **))dlsym(
        library, "Py_BytesMain") : NULL;
    if (!run)
        return sorry("Python was updated or removed. Run app/make.py again.");
    for (int i = 1; i < argc && count < 7; i++)
        words[count++] = argv[i];
    if (run(count, words))
        return sorry("Something went wrong. Start it in the terminal to see "
                     "what:\n\n.venv/bin/python editor.py");
    return 0;
}
