# -*- coding: utf-8 -*-
"""只读：dump 当前序列里每个片段 Motion（运动）组件的真实值。

PR 属性面板显示的数字和 ExtendScript `getValue()` 返回的字符串不一定是同一套
坐标语义，排查「画面为什么偏了 / 缩放为什么不对」时，直接 dump 比猜快。

用法：
    python scripts/pr_probe_motion.py

前置：Premiere 正在运行，且 窗口 → 扩展 → Pymiere Link 已显示「已就绪」。
"""
import json
import os
import sys

os.environ["no_proxy"] = "127.0.0.1,localhost"
os.environ["NO_PROXY"] = "127.0.0.1,localhost"

import pymiere.core as core  # noqa: E402

JSX = r'''
(function(){
  var seq = app.project.activeSequence;
  if (!seq) return JSON.stringify({err: "no active sequence"});
  var s = seq.getSettings();
  var info = {seqName: seq.name, w: s.videoFrameWidth, h: s.videoFrameHeight, clips: []};
  var vt = seq.videoTracks;
  for (var t = 0; t < vt.numTracks; t++) {
    var tr = vt[t];
    for (var c = 0; c < tr.clips.numItems; c++) {
      var cl = tr.clips[c];
      var rec = {track: t, clipIndex: c, name: cl.name,
                 start: cl.start.seconds, end: cl.end.seconds, motion: {}};
      var comps = cl.components;
      for (var i = 0; i < comps.numItems; i++) {
        var cp = comps[i];
        if (cp.displayName !== "Motion" && cp.displayName !== "运动") continue;
        for (var p = 0; p < cp.properties.numItems; p++) {
          var pr = cp.properties[p];
          try { rec.motion[pr.displayName] = String(pr.getValue()); }
          catch (e) { rec.motion[pr.displayName] = "ERR:" + e; }
        }
      }
      info.clips.push(rec);
    }
  }
  return JSON.stringify(info);
})();
'''


def main():
    try:
        version = core.eval_script('"ALIVE:" + app.version')
    except Exception as exc:  # noqa: BLE001 - 连不上就把检查清单打出来
        print("连接 Premiere 失败:", repr(exc))
        print("检查：1) PR 正在运行  2) 窗口 → 扩展 → Pymiere Link 已勾选并显示「已就绪」")
        return 1
    print("PR 版本:", version)

    raw = core.eval_script(JSX)
    data = raw if isinstance(raw, dict) else json.loads(raw)
    if data.get("err"):
        print("错误:", data["err"])
        return 1

    print("\n序列: %s  %s×%s" % (data["seqName"], data["w"], data["h"]))
    print("片段数: %d" % len(data["clips"]))
    for cl in data["clips"]:
        print("\n[track %d #%d] %s  (%.2fs – %.2fs)"
              % (cl["track"], cl["clipIndex"], cl["name"], cl["start"], cl["end"]))
        if not cl["motion"]:
            print("   （没有 Motion 组件）")
            continue
        for k, v in cl["motion"].items():
            print("   %-8s = %s" % (k, v))
    print("\n提示：位置/锚点都是 [x, y] 字符串；与序列中心对比即可判断是否偏移。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
