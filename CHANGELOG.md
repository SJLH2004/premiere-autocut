# Changelog

## v0.2.0 — 2026-11-07

- 新增 `scripts/pr_probe_motion.py` —— 只读 dump 当前序列每个片段的 Motion 组件真实值。
  PR 属性面板的显示值与 ExtendScript `getValue()` 返回的字符串不一定是同一套坐标语义，
  排查「画面偏移 / 缩放异常」时先看真实值，比猜快。
- 新增 `scripts/pr_reset_motion.py` —— 把 Motion 重置为「居中 + 100% + 0°」。
  默认 dry-run，必须 `--apply` 才写入；支持 `--filter` 按片段名筛选、`--center` 覆盖中心点。
  中心点默认取序列宽高的一半，不再依赖写死的分辨率。
- CI —— `ubuntu-latest` 已升级到 26.04，`actions/setup-python@v5` 在该镜像不再提供
  Python 3.9；最低版本固定在 `ubuntu-22.04`，另加 `ubuntu-latest` + Python 3.13 一路。

## v0.1.0

首个公开版本：基于 pymiere + 自研 CEP 桥接的 Premiere 时间线自动搭建，含代理流程、
入出点候选堆叠、交付前自检，以及 11 条实测踩坑记录。
