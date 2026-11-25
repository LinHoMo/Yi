# 时区数据归属与许可（runtime_tz）

本目录随包携带 pure-python `tzdata` 2026.6（Python Software Foundation，Apache-2.0），
供 `zoneinfo` 在离线／无系统 tzdata 的环境解析 IANA 时区名；源码：
https://github.com/python/tzdata 。

- `tzdata/zoneinfo/` 内为 `zic` 编译的 IANA 时区二进制；**IANA 时区数据库本体属
  public domain**（https://www.iana.org/time-zones ）。
- `tzdata-2026.6.dist-info/licenses/` 保留 Apache-2.0 许可原文与 LICENSE。
- 仅用于历史 UTC 偏移／DST 归一（年柱／月柱／月建按物理瞬间轴，日柱／时柱按当地
  标准时轴），不联网、不回写系统时区设置。
- 本副本为六爻科目自持数据：运行时**禁止跨科读** `bazi/data/runtime_tz/`。
- 升级：重下 `tzdata` wheel 解包到本目录，并在 `liuyao/docs/CHANGELOG.md` 登记版本与日期。
