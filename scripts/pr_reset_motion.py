# -*- coding: utf-8 -*-
"""把当前序列里片段的 Motion 重置为「居中 + 100% + 0°」。

默认只预览（dry-run），确认要写入再补 `--apply`。中心点默认取序列宽高的一半，
不再依赖写死的分辨率。

用法：
    python scripts/pr_reset_motion.py                          # 预览要改哪些片段
    python scripts/pr_reset_motion.py --apply                  # 真正写入
    python scripts/pr_reset_motion.py --apply --filter 已关联   # 只改名字含该子串的片段
    python scripts/pr_reset_motion.py --apply --center 2048 1152  # 手动指定中心点

前置：Premiere 正在运行，且 窗口 → 扩展 → Pymiere Link 已显示「已就绪」。
"""
import argparse
import json
import os
import sys

os.environ["no_proxy"] = "127.0.0.1,localhost"
os.environ["NO_PROXY"] = "127.0.0.1,localhost"

import pymiere.core as core  # noqa: E402

READ_JSX = r'''
(function(){
  var seq = app.project.activeSequence;
  if (!seq) return JSON.stringify({err: "no active sequence"});
  var s = seq.getSettings();
  var out = {w: s.videoFrameWidth, h: s.videoFrameHeight, clips: []};
  var vt = seq.videoTracks;
  for (var t = 0; t < vt.numTracks; t++) {
    for (var c = 0; c < vt[t].clips.numItems; c++) {
      var cl = vt[t].clips[c];
      if (String(cl.name).indexOf("__FILTER__") < 0 && "__FILTER__" !== "") continue;
      var m = {};
      var comps = cl.components;
      for (var i = 0; i < comps.numItems; i++) {
        var cp = comps[i];
        if (cp.displayName !== "Motion" && cp.displayName !== "运动") continue;
        for (var p = 0; p < cp.properties.numItems; p++) {
          var pr = cp.properties[p];
          try { m[pr.displayName] = String(pr.getValue()); } catch (e) { m[pr.displayName] = "ERR"; }
        }
      }
      out.clips.push({track: t, name: cl.name, motion: m});
    }
  }
  return JSON.stringify(out);
})();
'''

WRITE_JSX = r'''
(function(){
  var seq = app.project.activeSequence;
  if (!seq) return JSON.stringify({err: "no active sequence"});
  var CX = __CX__, CY = __CY__, log = [];
  var vt = seq.videoTracks;
  for (var t = 0; t < vt.numTracks; t++) {
    for (var c = 0; c < vt[t].clips.numItems; c++) {
      var cl = vt[t].clips[c];
      if (String(cl.name).indexOf("__FILTER__") < 0 && "__FILTER__" !== "") continue;
      var comps = cl.components;
      for (var i = 0; i < comps.numItems; i++) {
        var cp = comps[i];
        if (cp.displayName !== "Motion" && cp.displayName !== "运动") continue;
        for (var p = 0; p < cp.properties.numItems; p++) {
          var pr = cp.properties[p];
          var n = pr.displayName;
          try {
            if (n === "位置" || n === "锚点") pr.setValue([CX, CY]);
            else if (n === "缩放" || n === "缩放宽度") pr.setValue(100.0);
            else if (n === "旋转") pr.setValue(0.0);
            log.push(cl.name + " / " + n + " = " + String(pr.getValue()));
          } catch (e) { log.push(cl.name + " / " + n + " : ERR " + e); }
        }
      }
    }
  }
  return JSON.stringify({log: log});
})();
'''


def connect():
    try:
        return core.eval_script('"ALIVE:" + app.version')
    except Exception as exc:  # noqa: BLE001
        print("连接 Premiere 失败:", repr(exc))
        print("检查：1) PR 正在运行  2) 窗口 → 扩展 → Pymiere Link 已勾选并显示「已就绪」")
        return None


def main():
    ap = argparse.ArgumentParser(description="重置片段 Motion 为居中 + 100%")
    ap.add_argument("--apply", action="store_true", help="真正写入（默认只预览）")
    ap.add_argument("--filter", default="", help="只处理名字含该子串的片段")
    ap.add_argument("--center", nargs=2, type=float, metavar=("X", "Y"),
                    help="中心点坐标，默认取序列宽高的一半")
    args = ap.parse_args()

    version = connect()
    if version is None:
        return 1
    print("PR 版本:", version)

    raw = core.eval_script(READ_JSX.replace("__FILTER__", args.filter))
    data = raw if isinstance(raw, dict) else json.loads(raw)
    if data.get("err"):
        print("错误:", data["err"])
        return 1

    cx, cy = (args.center if args.center
              else (data["w"] / 2.0, data["h"] / 2.0))
    print("序列 %s×%s → 中心 (%.1f, %.1f)" % (data["w"], data["h"], cx, cy))
    print("匹配片段: %d" % len(data["clips"]))
    for cl in data["clips"]:
        print("  [track %d] %s  当前 Motion: %s"
              % (cl["track"], cl["name"], json.dumps(cl["motion"], ensure_ascii=False)))

    if not args.apply:
        print("\n这是预览。确认无误后加 --apply 真正写入。")
        return 0

    jsx = (WRITE_JSX.replace("__FILTER__", args.filter)
           .replace("__CX__", repr(cx)).replace("__CY__", repr(cy)))
    raw2 = core.eval_script(jsx)
    res = raw2 if isinstance(raw2, dict) else json.loads(raw2)
    if res.get("err"):
        print("错误:", res["err"])
        return 1
    print("\n已写入 %d 条属性：" % len(res["log"]))
    for line in res["log"]:
        print("  " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
