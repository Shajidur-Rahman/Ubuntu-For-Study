// Chronos HSC Top-Bar Study Ticker for GNOME Shell 45–51
// Reads ONLY ~/.cache/study-os/chronos.json (ZERO Firebase reads!).
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';

import { Extension } from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

export default class ChronosTopBarExtension extends Extension {
  enable() {
    this._cachePath = GLib.build_filenamev([GLib.get_home_dir(), '.cache', 'study-os', 'chronos.json']);
    this._indicator = new PanelMenu.Button(0.5, 'Chronos HSC Study Ticker', false);

    this._label = new St.Label({
      text: '⏳ HSC Study Mode',
      y_align: Clutter.ActorAlign.CENTER,
      style: 'font-weight: 700; padding: 0 8px;'
    });
    this._indicator.add_child(this._label);

    Main.panel.addToStatusArea(this.uuid, this._indicator, 1, 'center');

    // Watch cache file for instant updates whenever slices change
    try {
      const file = Gio.File.new_for_path(this._cachePath);
      this._monitor = file.monitor_file(Gio.FileMonitorFlags.NONE, null);
      this._monitorId = this._monitor.connect('changed', () => this._refresh());
    } catch (_e) {
      this._monitor = null;
    }

    // Light 60-second local tick (only reads local disk — 0 network / 0 Firebase)
    this._timeoutId = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 60, () => {
      this._refresh();
      return GLib.SOURCE_CONTINUE;
    });

    this._refresh();
  }

  _spawnAsync(argv) {
    try {
      GLib.spawn_async(null, argv, null, GLib.SpawnFlags.SEARCH_PATH, null);
    } catch (_e) {}
  }

  _computeDaysLeft(targetStr, fallback) {
    try {
      const parts = String(targetStr).split('-').map(Number);
      if (parts.length === 3) {
        const target = new Date(parts[0], parts[1] - 1, parts[2]);
        const now = new Date();
        const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
        return Math.max(0, Math.round((target - today) / 86400000));
      }
    } catch (_e) {}
    return fallback ?? 0;
  }

  _shortSlice(title) {
    const s = String(title || '').replace(/^[^•]+•\s*/, '').trim();
    return s.length > 26 ? s.slice(0, 25) + '…' : s;
  }

  _refresh() {
    let data = null;
    try {
      const [ok, bytes] = GLib.file_get_contents(this._cachePath);
      if (ok && bytes) {
        const text = new TextDecoder('utf-8').decode(bytes);
        data = JSON.parse(text);
      }
    } catch (_e) {}

    this._indicator.menu.removeAll();

    if (!data) {
      this._label.set_text('⏳ HSC Study • Run study-lock refresh');
      const refreshItem = new PopupMenu.PopupMenuItem('🔄 Sync Chronos Now');
      refreshItem.connect('activate', () => this._spawnAsync(['/usr/local/bin/chronos-sync', '--force']));
      this._indicator.menu.addMenuItem(refreshItem);
      return;
    }

    const days = this._computeDaysLeft(data.targetDate, data.daysLeft);
    const slices = data.slices || [];
    const done = slices.filter(s => s.isCompleted).length;
    const total = slices.length;
    const nextSlice = slices.find(s => !s.isCompleted);

    if (nextSlice) {
      const badge = nextSlice.shortBadge || this._shortSlice(nextSlice.displayTitle);
      this._label.set_text(`⏳ ${days}d  •  ${done}/${total}  •  ▶ ${badge}`);
    } else if (total > 0) {
      this._label.set_text(`⏳ ${days}d  •  ✓ ${done}/${total} DONE!`);
    } else {
      this._label.set_text(`⏳ ${days}d to ${data.examTitle || 'Exam'}`);
    }

    // Header
    const headerText = `🎯 ${data.examTitle || 'HSC Test Exam'}: ${days} days left (${data.targetDate || ''})`;
    const headerItem = new PopupMenu.PopupMenuItem(headerText, { reactive: false });
    this._indicator.menu.addMenuItem(headerItem);

    const metaText = `🔥 Level ${data.level || 1}  •  ${data.streakDays || 0}d streak  •  ${done}/${total} slices`;
    const metaItem = new PopupMenu.PopupMenuItem(metaText, { reactive: false });
    this._indicator.menu.addMenuItem(metaItem);
    this._indicator.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

    // Interactive slice checklist (clicking toggles completion in Chronos Cloud + updates wallpaper!)
    for (const s of slices.slice(0, 10)) {
      const prefix = s.isCompleted ? '✓ ' : (s === nextSlice ? '▶ ' : '☐ ');
      const item = new PopupMenu.PopupMenuItem(prefix + s.displayTitle);
      item.connect('activate', () => {
        this._spawnAsync(['/usr/local/bin/chronos-sync', 'toggle', s.sliceId]);
      });
      this._indicator.menu.addMenuItem(item);
    }

    this._indicator.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

    // Quick study actions
    const sprintItem = new PopupMenu.PopupMenuItem('🔥 Start 50m Nuclear Exam Sprint (Blocks YT)');
    sprintItem.connect('activate', () => {
      this._spawnAsync(['sudo', '-n', '/usr/local/bin/study-timer-daemon', 'sprint', '50']);
    });
    this._indicator.menu.addMenuItem(sprintItem);

    const openChronos = new PopupMenu.PopupMenuItem('⏳ Open Chronos HSC Web Studio');
    openChronos.connect('activate', () => {
      this._spawnAsync(['xdg-open', 'https://to-do-task-842bb.web.app']);
    });
    this._indicator.menu.addMenuItem(openChronos);

    const refreshItem = new PopupMenu.PopupMenuItem('🔄 Refresh Chronos Cache Now');
    refreshItem.connect('activate', () => {
      this._spawnAsync(['/usr/local/bin/chronos-sync', '--force']);
    });
    this._indicator.menu.addMenuItem(refreshItem);
  }

  disable() {
    if (this._timeoutId) {
      GLib.Source.remove(this._timeoutId);
      this._timeoutId = null;
    }
    if (this._monitor && this._monitorId) {
      this._monitor.disconnect(this._monitorId);
      this._monitor.cancel();
      this._monitor = null;
      this._monitorId = null;
    }
    if (this._indicator) {
      this._indicator.destroy();
      this._indicator = null;
    }
  }
}
