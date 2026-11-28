#!/usr/bin/env python3
#
# Regenerate the xdot.py screenshots in this wiki.
#
# Usage, from anywhere:
#
#   python3 screenshots.py [--xdot DIR] [--output DIR] [names...]
#
# It needs an X11 desktop session.  The windows briefly appear on screen, and
# are read back from the root window, so that the screenshots include the
# window manager's decorations and any dialog on top.  Don't touch the mouse
# or other windows while it runs.
#
# Writes xdot-*.png and the xdot-*_small.png thumbnails linked from README.md.
#

import argparse
import os
import sys
import time


HERE = os.path.dirname(os.path.abspath(__file__))
THUMBNAIL_SIZE = 256


def parse_args():
    parser = argparse.ArgumentParser(description='Regenerate the xdot.py screenshots in this wiki.')
    parser.add_argument('--xdot', default=os.path.dirname(HERE),
                        help='xdot.py source tree (default: %(default)s)')
    parser.add_argument('--output', default=HERE,
                        help='output directory (default: %(default)s)')
    parser.add_argument('names', nargs='*',
                        help='screenshots to take (default: all)')
    return parser.parse_args()


def main():
    args = parse_args()

    sys.path.insert(0, os.path.abspath(args.xdot))

    import gi
    gi.require_version('Gtk', '3.0')
    gi.require_version('Gdk', '3.0')
    gi.require_version('GdkPixbuf', '2.0')
    from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

    import xdot.ui

    def pump(seconds=0.0):
        deadline = time.monotonic() + seconds
        while True:
            while Gtk.events_pending():
                Gtk.main_iteration_do(False)
            if time.monotonic() >= deadline:
                break
            time.sleep(0.01)

    def capture(window, path):
        # Read the screen rather than the window, so that windows stacked on
        # top (dialogs) show up too.
        gdkwindow = window.get_window()
        frame = gdkwindow.get_frame_extents()
        root = Gdk.get_default_root_window()
        pixbuf = Gdk.pixbuf_get_from_window(root, frame.x, frame.y, frame.width, frame.height)
        pixbuf.savev(path, 'png', [], [])
        w, h = pixbuf.get_width(), pixbuf.get_height()
        scale = THUMBNAIL_SIZE / max(w, h)
        small = pixbuf.scale_simple(round(w * scale), round(h * scale), GdkPixbuf.InterpType.HYPER)
        base, ext = os.path.splitext(path)
        small.savev(base + '_small' + ext, 'png', [], [])
        print('%s (%ux%u)' % (path, w, h))

    def open_window(window_class, size, dotcode, filename=None):
        window = window_class()
        window.resize(*size)
        window.set_keep_above(True)
        window.move(64, 64)
        window.set_dotcode(dotcode, filename)
        window.show_all()
        window.present()
        pump(1.0)
        return window

    def read(path):
        with open(path, 'rb') as f:
            return f.read()

    output = args.output
    # gprof2dot's tests/prof/gnu1.dot, a profile of GNU make.
    profile_dot = os.path.join(HERE, 'profile.dot')

    def profile1():
        window = open_window(xdot.ui.DotWindow, (640, 640), read(profile_dot), profile_dot)
        window.dotwidget.zoom_to_fit()
        pump(0.5)
        capture(window, os.path.join(output, 'xdot-profile1.png'))
        window.destroy()

    def profile2():
        window = open_window(xdot.ui.DotWindow, (640, 640), read(profile_dot), profile_dot)
        dotwidget = window.dotwidget
        # Center on the "eval" node, where the call graph fans out.
        node, = [node for node in dotwidget.graph.nodes if node.id == b'4']
        dotwidget.zoom_ratio = 1.0
        dotwidget.x = node.x + 90
        dotwidget.y = node.y + 140
        dotwidget.queue_draw()
        pump(0.5)
        capture(window, os.path.join(output, 'xdot-profile2.png'))
        window.destroy()

    cfg_dot = os.path.join(HERE, 'cfg.dot')

    def cfg():
        window = open_window(xdot.ui.DotWindow, (360, 860), read(cfg_dot), cfg_dot)
        window.dotwidget.zoom_to_fit()
        pump(0.5)
        capture(window, os.path.join(output, 'xdot-cfg.png'))
        window.destroy()

    def sample():
        # The window of sample.py, after clicking the Hello node.
        import sample as sample_module
        window = open_window(sample_module.MyDotWindow, (640, 480), sample_module.dotcode)
        dotwidget = window.dotwidget
        node, = [node for node in dotwidget.graph.nodes if node.id == b'Hello']

        def take():
            pump(1.0)
            capture(window, os.path.join(output, 'xdot-sample.png'))
            for toplevel in Gtk.Window.list_toplevels():
                if isinstance(toplevel, Gtk.MessageDialog):
                    toplevel.response(Gtk.ResponseType.OK)
            return False

        GLib.timeout_add(100, take)
        # Blocks in Gtk.Dialog.run() until take() dismisses the dialog.
        dotwidget.emit('clicked', node.url, None)
        window.destroy()

    screenshots = {
        'profile1': profile1,
        'profile2': profile2,
        'cfg': cfg,
        'sample': sample,
    }
    for name in args.names or screenshots:
        screenshots[name]()
    pump()


if __name__ == '__main__':
    main()
