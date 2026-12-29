"""Minimal logind, GDM and session manager so a headless Shell can sleep, lock and inhibit.

Commands arrive on stdin, one per line: sleep 0|1, Lock, Unlock, inhibit FLAGS.
"""

import os

from gi.repository import Gio, GLib

LOGIN = "org.freedesktop.login1"
SESSION = "/org/freedesktop/login1/session/c1"
AUTO = "/org/freedesktop/login1/session/auto"
MANAGER = "/org/gnome/SessionManager"
V = GLib.Variant


def method(name, inputs="", outputs=""):
    args = [(t, "in") for t in inputs.split()] + [(t, "out") for t in outputs.split()]
    body = "".join(f'<arg type="{t}" direction="{d}"/>' for t, d in args)
    return f'<method name="{name}">{body}</method>'


def prop(name, kind):
    return f'<property name="{name}" type="{kind}" access="read"/>'


INTERFACES = {
    f"{LOGIN}.Manager": method("GetSession", "s", "o")
    + method("GetUser", "u", "o")
    + method("ListSessions", "", "a(susso)")
    + method("Inhibit", "s s s s", "h")
    + method("CanSuspend", "", "s")
    + method("CanPowerOff", "", "s")
    + method("CanReboot", "", "s")
    + method("CanRebootToBootLoaderMenu", "", "s")
    + '<signal name="PrepareForSleep"><arg type="b"/></signal>',
    f"{LOGIN}.Session": method("SetLockedHint", "b")
    + '<signal name="Lock"/><signal name="Unlock"/>'
    + "".join(prop(n, "s") for n in ("Id", "State", "Class", "Type"))
    + "".join(prop(n, "b") for n in ("Active", "Remote", "LockedHint")),
    f"{LOGIN}.User": prop("Display", "(so)") + prop("Sessions", "a(so)"),
    "org.gnome.DisplayManager.Manager": method("RegisterSession") + prop("Version", "s"),
    "org.gnome.SessionManager": method("RegisterClient", "s s", "o")
    + method("Setenv", "s s")
    + method("IsInhibited", "u", "b")
    + method("Inhibit", "s u s u", "u")
    + method("Uninhibit", "u")
    + prop("InhibitedActions", "u")
    + prop("SessionIsActive", "b")
    + prop("SessionName", "s"),
}
XML = "".join(f'<interface name="{n}">{body}</interface>' for n, body in INTERFACES.items())
INFO = {i.name: i for i in Gio.DBusNodeInfo.new_for_xml(f"<node>{XML}</node>").interfaces}
inhibited = 0


def call(_conn, _sender, _path, interface, name, _args, reply):
    if name == "Inhibit" and interface.startswith(LOGIN):
        read, write = os.pipe()
        fds = Gio.UnixFDList.new()
        fds.append(write)
        reply.return_value_with_unix_fd_list(V("(h)", (0,)), fds)
        os.close(read)
        os.close(write)
        return
    reply.return_value(
        {
            "GetSession": V("(o)", (SESSION,)),
            "GetUser": V("(o)", ("/org/freedesktop/login1/user/u",)),
            "ListSessions": V("(a(susso))", ([("c1", os.getuid(), "t", "seat0", SESSION)],)),
            "RegisterClient": V("(o)", (MANAGER + "/Client1",)),
            "IsInhibited": V("(b)", (bool(inhibited),)),
            "Inhibit": V("(u)", (1,)),
        }.get(name, V("(s)", ("yes",)) if name.startswith("Can") else None)
    )


def read(_conn, _sender, _path, _interface, name):
    return {
        "Id": V("s", "c1"),
        "State": V("s", "active"),
        "Class": V("s", "user"),
        "Type": V("s", "wayland"),
        "Active": V("b", True),
        "Remote": V("b", False),
        "LockedHint": V("b", False),
        "Display": V("(so)", ("c1", SESSION)),
        "Sessions": V("a(so)", [("c1", SESSION)]),
        "Version": V("s", "48.0"),
        "InhibitedActions": V("u", inhibited),
        "SessionIsActive": V("b", True),
        "SessionName": V("s", "gnome"),
    }[name]


def connect(variable):
    flags = Gio.DBusConnectionFlags
    return Gio.DBusConnection.new_for_address_sync(
        os.environ[variable],
        flags.AUTHENTICATION_CLIENT | flags.MESSAGE_BUS_CONNECTION,
        None,
        None,
    )


system, session = connect("DBUS_SYSTEM_BUS_ADDRESS"), connect("DBUS_SESSION_BUS_ADDRESS")
for bus, path, name in [
    (system, "/org/freedesktop/login1", f"{LOGIN}.Manager"),
    (system, SESSION, f"{LOGIN}.Session"),
    (system, AUTO, f"{LOGIN}.Session"),
    (system, "/org/freedesktop/login1/user/u", f"{LOGIN}.User"),
    (system, "/org/gnome/DisplayManager/Manager", "org.gnome.DisplayManager.Manager"),
    (session, MANAGER, "org.gnome.SessionManager"),
]:
    bus.register_object(path, INFO[name], call, read, None)
for bus, name in [
    (system, LOGIN),
    (system, "org.gnome.DisplayManager"),
    (session, "org.gnome.SessionManager"),
]:
    Gio.bus_own_name_on_connection(bus, name, Gio.BusNameOwnerFlags.NONE, None, None)


def act(command, *value):
    global inhibited
    if command == "sleep":
        body = V("(b)", (value[0] == "1",))
        manager = f"{LOGIN}.Manager"
        system.emit_signal(None, "/org/freedesktop/login1", manager, "PrepareForSleep", body)
    elif command in ("Lock", "Unlock"):
        for path in (SESSION, AUTO):
            system.emit_signal(None, path, f"{LOGIN}.Session", command, None)
    elif command == "inhibit":
        inhibited = int(value[0])
        changed = {"InhibitedActions": V("u", inhibited)}
        body = V("(sa{sv}as)", ("org.gnome.SessionManager", changed, []))
        properties = "org.freedesktop.DBus.Properties"
        session.emit_signal(None, MANAGER, properties, "PropertiesChanged", body)


def commands(*_):
    data = os.read(0, 4096).decode()
    for line in data.splitlines():
        act(*line.split())
    return bool(data)


GLib.io_add_watch(0, GLib.PRIORITY_DEFAULT, GLib.IO_IN | GLib.IO_HUP, commands)
GLib.MainLoop().run()
