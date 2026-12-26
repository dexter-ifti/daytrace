# GDK investigation

The previous X11 error-trap assertion has no captured native stack. A completed Future could post a callback against a closed Window. The worker also owned a reference to the widget and could release it outside the GTK thread. These are plausible hazards, not an established explanation of the X11 failure. The drawing area uses main-loop draw and gesture callbacks. No GTK operations belong in data workers.

The worker now owns a plain client, closes demo SQLite on its owning thread after queued writes, and posts weak references and serial numbers to GLib. Close invalidates pending reads and late completions. No worker joins block the normal close handler. The stress harness joins to assert cleanup.

On Ubuntu Xvfb with Cairo, ran three independent processes with 16 window cycles each, G_DEBUG=fatal-criticals. All completed, including immediate closes and 36 cycles with 14 view changes, resize, date shifts and redundant refreshes. Software rendering emitted DRI3 warnings. Repeat on Fedora with hardware rendering and capture a native backtrace if the assertion returns.

```
G_DEBUG=fatal-criticals CYCLES=16 dbus-run-session -- xvfb-run -a python scripts/stress.py
```

The final expanded interface also completed CYCLES=30 in a separate process with fatal criticals. This is additional Xvfb evidence only.
