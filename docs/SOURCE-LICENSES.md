# 书证转录本许可登记（SOURCE-LICENSES）

> 本表逐份登记两科 `data/sources/*.provenance.json` 指向的书证转录本授权状态；
> 数据从各 provenance 实际读取，不凭印象填。机器可读记录在文末
> `source-licenses-json` 代码块；门禁 `devkit/check_source_licenses.py` 解析该块并与
> 在盘 provenance 集合对拍（一源一行，不多不少）。

## 字段口径

| 字段 | 含义 |
|---|---|
| `source_file` | 转录本在仓内的相对路径（provenance 的 `source_file`，登记主键） |
| `provenance` | 对应 provenance JSON 相对仓根路径 |
| `disc` | 所属学科：`bazi` / `liuyao` |
| `upstream_work` | 古籍题名（照录 provenance 的 `title`/`work`） |
| `repo_path` | 上游仓库内路径或维基文库页路径；无则为空 |
| `url` | 上游文件 URL；`declared` 时为许可证条款 URL，必填 |
| `license_status` | `declared`＝授权条款已核到并登记；`unknown`＝授权状态未判定 |
| `license` | `declared` 必填许可证标识；`unknown` 留空 |
| `note` | `unknown` 必填：缺什么材料才能判定；`declared` 注明核验口径与例外 |

## 汇总

- 在册书证转录本 **40** 份：`declared` **11** 份，`unknown` **29** 份。
- **古籍原作**均为明清及更早著作，原作文本属公有领域；本仓登记的是**转录/校点贡献**的授权状态，不改变原作公有领域性质。
- `unknown` 不代表可自由使用：在上游授权条款核定前，该转录本不随发布包对外分发（`data/sources/` 本就属发布包排除面）。

## 一、declared：维基文库转录本（CC BY-SA 4.0）

核验口径（2026-11-20）：zh.wikisource.org 文章页 `<link rel="license">` 指向
`https://creativecommons.org/licenses/by-sa/4.0/deed.zh`，即站点统一标注 CC BY-SA 4.0；
单页若另有许可标注以该页为准。

| source_file | 学科 | 题名 | repo_path | license |
|---|---|---|---|---|
| `data/sources/bushi_zhengzong.wikitext.txt` | liuyao | 卜筮正宗 | wiki/%E5%8D%9C%E7%AD%AE%E6%AD%A3%E5%AE%97%EF%BC%88%E6%B2%B3%E6%BD%9E%E6%AD%A6%E5%AD%90%E9%BE%84%E6%A0%A1%E6%9C%AC%EF%BC%89 | CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域） |
| `data/sources/di-tian-sui-chan-wei.wikitext.txt` | bazi | 滴天髓闡微 | wiki/%E6%BB%B4%E5%A4%A9%E9%AB%93%E9%97%A1%E5%BE%AE | CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域） |
| `data/sources/di-tian-sui.wikitext.txt` | bazi | 滴天髓 | wiki/%E6%BB%B4%E5%A4%A9%E9%AB%93 | CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域） |
| `data/sources/huangjin_ce.wikitext.txt` | liuyao | 《黄金策》题明·刘基著 | wiki/%E9%BB%84%E9%87%91%E7%AD%96 | CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域） |
| `data/sources/huozhulin.wikitext.txt` | liuyao | 火珠林 | — | CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域） |
| `data/sources/qiong-tong-bao-jian.wikitext.txt` | bazi | 穷通宝鉴 | wiki/%E7%A9%B7%E9%80%9A%E5%AE%9D%E9%89%B4 | CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域） |
| `data/sources/sanming_tonghui_siku.dz.txt` | bazi | 三命通会（四库全书本） | — | CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域） |
| `data/sources/sanming_tonghui_siku.wikitext.txt` | bazi | 三命通會（四庫全書本·維基文庫轉錄） | — | CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域；raw 抓取件，不随包分发） |
| `data/sources/shen-feng-tong-kao.wikitext.txt` | bazi | 神峰通考 | wiki/%E7%A5%9E%E5%B3%B0%E9%80%9A%E8%80%83 | CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域） |
| `data/sources/yuan-hai-zi-ping.wikitext.txt` | bazi | 淵海子平 | wiki/%E6%B7%B5%E6%B5%B7%E5%AD%90%E5%B9%B3 | CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域） |
| `data/sources/zengshan_buyi.wikitext.txt` | liuyao | 增刪卜易（清·野鶴老人 著，李文輝 等編） | wiki/%E5%A2%9E%E5%88%AA%E5%8D%9C%E6%98%93 | CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域） |

## 二、unknown：殆知阁志愿转录本（上游许可未登记）

上游仓库 `garychowcmu/daizhigev20`（https://github.com/garychowcmu/daizhigev20 ）。
2026-11-20 实测：GitHub API `/license` 返回 404，仓库根目录无 `LICENSE`/`COPYING`/`NOTICE`，
README 未声明任何许可条款。判定所需材料见各行 note；在此之前一律 `unknown`，
**不得**为了让门变绿而伪造 `declared`。

| source_file | 学科 | 题名 | 上游文件 url |
|---|---|---|---|
| `data/sources/bushi_quanshu_dz.dz.txt` | liuyao | 卜筮全书 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%8D%9C%E7%AD%AE%E5%85%A8%E4%B9%A6.txt |
| `data/sources/bushi_zhengzong_dz.dz.txt` | liuyao | 卜筮正宗 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%8D%9C%E7%AD%AE%E6%AD%A3%E5%AE%97.txt |
| `data/sources/ditian_sui_chanwei_dz.dz.txt` | bazi | 滴天髓闡微 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%BB%B4%E5%A4%A9%E9%AB%93%E9%98%90%E5%BE%AE.txt |
| `data/sources/duanyi_tianji_dz.dz.txt` | liuyao | 断易天机 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%96%AD%E6%98%93%E5%A4%A9%E6%9C%BA.txt |
| `data/sources/huangji_jingshi_shu_dz.dz.txt` | bazi | 皇极经世书 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E7%9A%87%E6%9E%81%E7%BB%8F%E4%B8%96%E4%B9%A6.txt |
| `data/sources/huangjince_dz.dz.txt` | liuyao | 黃金策 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E9%BB%84%E9%87%91%E7%AD%96.txt |
| `data/sources/huozhulin_dz.dz.txt` | liuyao | 火珠林 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E7%81%AB%E7%8F%A0%E6%9E%97.txt |
| `data/sources/jingshi_yizhuan_dz.dz.txt` | liuyao | 京氏易传 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E4%BA%AC%E6%B0%8F%E6%98%93%E4%BC%A0.txt |
| `data/sources/lantai_miaoxuan_dz.dz.txt` | bazi | 兰台妙选 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%85%B0%E5%8F%B0%E5%A6%99%E9%80%89.txt |
| `data/sources/lixuzhong_mingshu_dz.dz.txt` | bazi | 李虚中命书 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%9D%8E%E8%99%9A%E4%B8%AD%E5%91%BD%E4%B9%A6.txt |
| `data/sources/mingli_tanyuan_dz.dz.txt` | bazi | 命理探源 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%91%BD%E7%90%86%E6%8E%A2%E6%BA%90.txt |
| `data/sources/qianli_minggao_dz.dz.txt` | bazi | 千里命稿 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%8D%83%E9%87%8C%E5%91%BD%E7%A8%BF.txt |
| `data/sources/qiong_tong_bao_jian_dz.dz.txt` | bazi | 穷通宝鉴 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E7%A9%B7%E9%80%9A%E5%AE%9D%E9%89%B4.txt |
| `data/sources/sanming_tonghui_dz.dz.txt` | bazi | 三命通会 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E4%B8%89%E5%91%BD%E9%80%9A%E4%BC%9A.txt |
| `data/sources/sanming_zhimi_fu_dz.dz.txt` | bazi | 三命指迷赋 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E4%B8%89%E5%91%BD%E6%8C%87%E8%BF%B7%E8%B5%8B.txt |
| `data/sources/shenfeng_tongkao_dz.dz.txt` | bazi | 神峰通考 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E7%A5%9E%E5%B3%B0%E9%80%9A%E8%80%83.txt |
| `data/sources/wenwang_jinqianke_dz.dz.txt` | liuyao | 文王金钱课 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%96%87%E7%8E%8B%E9%87%91%E9%92%B1%E8%AF%BE.txt |
| `data/sources/wuxing_dayi_dz.dz.txt` | bazi | 五行大义 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E4%BA%94%E8%A1%8C%E5%A4%A7%E4%B9%89.txt |
| `data/sources/wuxing_jingji_dz.dz.txt` | bazi | 五行精纪 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E4%BA%94%E8%A1%8C%E7%B2%BE%E7%BA%AA.txt |
| `data/sources/yiin_dz.dz.txt` | bazi | 易隐 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%98%93%E9%9A%90.txt |
| `data/sources/yiin_dz.dz.txt` | liuyao | 易隐 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%98%93%E9%9A%90.txt |
| `data/sources/yilin_buyi_dz.dz.txt` | liuyao | 易林补遗 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%98%93%E6%9E%97%E8%A1%A5%E9%81%97.txt |
| `data/sources/yimao_dz.dz.txt` | bazi | 易冒 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%98%93%E5%86%92.txt |
| `data/sources/yimao_dz.dz.txt` | liuyao | 易冒 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%98%93%E5%86%92.txt |
| `data/sources/yuanhai_ziping_dz.dz.txt` | bazi | 渊海子平 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%B8%8A%E6%B5%B7%E5%AD%90%E5%B9%B3.txt |
| `data/sources/yuzhao_dingzhen_dz.dz.txt` | bazi | 玉照定真经 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E7%8E%89%E7%85%A7%E5%AE%9A%E7%9C%9F%E7%BB%8F.txt |
| `data/sources/zengshan_buyi_dz.dz.txt` | liuyao | 增刪卜易 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%A2%9E%E5%88%A0%E5%8D%9C%E6%98%93.txt |
| `data/sources/zhouyi_shangzhan_dz.dz.txt` | liuyao | 周易尚占 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%91%A8%E6%98%93%E5%B0%9A%E5%8D%A0.txt |
| `data/sources/ziping_zhenquan_pingzhu_dz.dz.txt` | bazi | 子平真诠评注 | https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%AD%90%E5%B9%B3%E7%9C%9F%E8%AF%A0%E8%AF%84%E6%B3%A8.txt |

## 三、机器可读记录

```source-licenses-json
{
  "schema": "yi-source-licenses/1",
  "records": [
    {
      "source_file": "data/sources/bushi_quanshu_dz.dz.txt",
      "provenance": "liuyao/data/sources/bushi_quanshu_dz.provenance.json",
      "disc": "liuyao",
      "upstream_work": "卜筮全书",
      "repo_path": "易藏/术数/卜筮全书.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%8D%9C%E7%AD%AE%E5%85%A8%E4%B9%A6.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/bushi_zhengzong.wikitext.txt",
      "provenance": "liuyao/data/sources/bushi_zhengzong.provenance.json",
      "disc": "liuyao",
      "upstream_work": "卜筮正宗",
      "repo_path": "wiki/%E5%8D%9C%E7%AD%AE%E6%AD%A3%E5%AE%97%EF%BC%88%E6%B2%B3%E6%BD%9E%E6%AD%A6%E5%AD%90%E9%BE%84%E6%A0%A1%E6%9C%AC%EF%BC%89",
      "url": "https://creativecommons.org/licenses/by-sa/4.0/deed.zh",
      "license_status": "declared",
      "license": "CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域）",
      "note": "维基文库站点页头 <link rel=\"license\"> 实测标注 CC BY-SA 4.0；单页若另有许可标注以该页为准。原作年代与页内注记见 provenance。"
    },
    {
      "source_file": "data/sources/bushi_zhengzong_dz.dz.txt",
      "provenance": "liuyao/data/sources/bushi_zhengzong_dz.provenance.json",
      "disc": "liuyao",
      "upstream_work": "卜筮正宗",
      "repo_path": "易藏/术数/卜筮正宗.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%8D%9C%E7%AD%AE%E6%AD%A3%E5%AE%97.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/di-tian-sui-chan-wei.wikitext.txt",
      "provenance": "bazi/data/sources/di-tian-sui-chan-wei.provenance.json",
      "disc": "bazi",
      "upstream_work": "滴天髓闡微",
      "repo_path": "wiki/%E6%BB%B4%E5%A4%A9%E9%AB%93%E9%97%A1%E5%BE%AE",
      "url": "https://creativecommons.org/licenses/by-sa/4.0/deed.zh",
      "license_status": "declared",
      "license": "CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域）",
      "note": "维基文库站点页头 <link rel=\"license\"> 实测标注 CC BY-SA 4.0；单页若另有许可标注以该页为准。原作年代与页内注记见 provenance。"
    },
    {
      "source_file": "data/sources/di-tian-sui.wikitext.txt",
      "provenance": "bazi/data/sources/di-tian-sui.provenance.json",
      "disc": "bazi",
      "upstream_work": "滴天髓",
      "repo_path": "wiki/%E6%BB%B4%E5%A4%A9%E9%AB%93",
      "url": "https://creativecommons.org/licenses/by-sa/4.0/deed.zh",
      "license_status": "declared",
      "license": "CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域）",
      "note": "维基文库站点页头 <link rel=\"license\"> 实测标注 CC BY-SA 4.0；单页若另有许可标注以该页为准。原作年代与页内注记见 provenance。"
    },
    {
      "source_file": "data/sources/ditian_sui_chanwei_dz.dz.txt",
      "provenance": "bazi/data/sources/ditian_sui_chanwei_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "滴天髓闡微",
      "repo_path": "易藏/术数/滴天髓阐微.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%BB%B4%E5%A4%A9%E9%AB%93%E9%98%90%E5%BE%AE.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/duanyi_tianji_dz.dz.txt",
      "provenance": "liuyao/data/sources/duanyi_tianji_dz.provenance.json",
      "disc": "liuyao",
      "upstream_work": "断易天机",
      "repo_path": "易藏/术数/断易天机.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%96%AD%E6%98%93%E5%A4%A9%E6%9C%BA.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/huangji_jingshi_shu_dz.dz.txt",
      "provenance": "bazi/data/sources/huangji_jingshi_shu_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "皇极经世书",
      "repo_path": "易藏/术数/皇极经世书.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E7%9A%87%E6%9E%81%E7%BB%8F%E4%B8%96%E4%B9%A6.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/huangjin_ce.wikitext.txt",
      "provenance": "liuyao/data/sources/huangjin_ce.provenance.json",
      "disc": "liuyao",
      "upstream_work": "《黄金策》题明·刘基著",
      "repo_path": "wiki/%E9%BB%84%E9%87%91%E7%AD%96",
      "url": "https://creativecommons.org/licenses/by-sa/4.0/deed.zh",
      "license_status": "declared",
      "license": "CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域）",
      "note": "维基文库站点页头 <link rel=\"license\"> 实测标注 CC BY-SA 4.0；单页若另有许可标注以该页为准。原作年代与页内注记见 provenance。"
    },
    {
      "source_file": "data/sources/huangjince_dz.dz.txt",
      "provenance": "liuyao/data/sources/huangjince_dz.provenance.json",
      "disc": "liuyao",
      "upstream_work": "黃金策",
      "repo_path": "易藏/术数/黄金策.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E9%BB%84%E9%87%91%E7%AD%96.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/huozhulin.wikitext.txt",
      "provenance": "liuyao/data/sources/huozhulin.provenance.json",
      "disc": "liuyao",
      "upstream_work": "火珠林",
      "repo_path": "",
      "url": "https://creativecommons.org/licenses/by-sa/4.0/deed.zh",
      "license_status": "declared",
      "license": "CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域）",
      "note": "维基文库站点页头 <link rel=\"license\"> 实测标注 CC BY-SA 4.0；单页若另有许可标注以该页为准。原作年代与页内注记见 provenance。"
    },
    {
      "source_file": "data/sources/huozhulin_dz.dz.txt",
      "provenance": "liuyao/data/sources/huozhulin_dz.provenance.json",
      "disc": "liuyao",
      "upstream_work": "火珠林",
      "repo_path": "易藏/术数/火珠林.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E7%81%AB%E7%8F%A0%E6%9E%97.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/jingshi_yizhuan_dz.dz.txt",
      "provenance": "liuyao/data/sources/jingshi_yizhuan_dz.provenance.json",
      "disc": "liuyao",
      "upstream_work": "京氏易传",
      "repo_path": "易藏/术数/京氏易传.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E4%BA%AC%E6%B0%8F%E6%98%93%E4%BC%A0.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/lantai_miaoxuan_dz.dz.txt",
      "provenance": "bazi/data/sources/lantai_miaoxuan_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "兰台妙选",
      "repo_path": "易藏/术数/兰台妙选.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%85%B0%E5%8F%B0%E5%A6%99%E9%80%89.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/lixuzhong_mingshu_dz.dz.txt",
      "provenance": "bazi/data/sources/lixuzhong_mingshu_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "李虚中命书",
      "repo_path": "易藏/术数/李虚中命书.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%9D%8E%E8%99%9A%E4%B8%AD%E5%91%BD%E4%B9%A6.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/mingli_tanyuan_dz.dz.txt",
      "provenance": "bazi/data/sources/mingli_tanyuan_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "命理探源",
      "repo_path": "易藏/术数/命理探源.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%91%BD%E7%90%86%E6%8E%A2%E6%BA%90.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/qianli_minggao_dz.dz.txt",
      "provenance": "bazi/data/sources/qianli_minggao_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "千里命稿",
      "repo_path": "易藏/术数/千里命稿.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%8D%83%E9%87%8C%E5%91%BD%E7%A8%BF.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/qiong-tong-bao-jian.wikitext.txt",
      "provenance": "bazi/data/sources/qiong-tong-bao-jian.provenance.json",
      "disc": "bazi",
      "upstream_work": "穷通宝鉴",
      "repo_path": "wiki/%E7%A9%B7%E9%80%9A%E5%AE%9D%E9%89%B4",
      "url": "https://creativecommons.org/licenses/by-sa/4.0/deed.zh",
      "license_status": "declared",
      "license": "CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域）",
      "note": "维基文库站点页头 <link rel=\"license\"> 实测标注 CC BY-SA 4.0；单页若另有许可标注以该页为准。原作年代与页内注记见 provenance。"
    },
    {
      "source_file": "data/sources/qiong_tong_bao_jian_dz.dz.txt",
      "provenance": "bazi/data/sources/qiong_tong_bao_jian_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "穷通宝鉴",
      "repo_path": "易藏/术数/穷通宝鉴.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E7%A9%B7%E9%80%9A%E5%AE%9D%E9%89%B4.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/sanming_tonghui_dz.dz.txt",
      "provenance": "bazi/data/sources/sanming_tonghui_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "三命通会",
      "repo_path": "易藏/术数/三命通会.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E4%B8%89%E5%91%BD%E9%80%9A%E4%BC%9A.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/sanming_tonghui_siku.dz.txt",
      "provenance": "bazi/data/sources/sanming_tonghui_siku.provenance.json",
      "disc": "bazi",
      "upstream_work": "三命通会（四库全书本）",
      "repo_path": "",
      "url": "https://creativecommons.org/licenses/by-sa/4.0/deed.zh",
      "license_status": "declared",
      "license": "CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域）",
      "note": "维基文库站点页头 <link rel=\"license\"> 实测标注 CC BY-SA 4.0；单页若另有许可标注以该页为准。原作年代与页内注记见 provenance。"
    },
    {
      "source_file": "data/sources/sanming_tonghui_siku.wikitext.txt",
      "provenance": "bazi/data/sources/sanming_tonghui_siku_wikitext.provenance.json",
      "disc": "bazi",
      "upstream_work": "三命通會（四庫全書本·維基文庫轉錄）",
      "repo_path": "",
      "url": "https://creativecommons.org/licenses/by-sa/4.0/deed.zh",
      "license_status": "declared",
      "license": "CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域）",
      "note": "与在册 `sanming_tonghui_siku.dz.txt` 同册的抓取 raw 变体（wikitext 原始件）；同一维基文库渠道，站点页头 <link rel=\"license\"> 实测标注 CC BY-SA 4.0。该 raw 按 .gitignore 不入库、不随发布包分发；在库校订真源为同册 dz 本。"
    },
    {
      "source_file": "data/sources/sanming_zhimi_fu_dz.dz.txt",
      "provenance": "bazi/data/sources/sanming_zhimi_fu_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "三命指迷赋",
      "repo_path": "易藏/术数/三命指迷赋.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E4%B8%89%E5%91%BD%E6%8C%87%E8%BF%B7%E8%B5%8B.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/shen-feng-tong-kao.wikitext.txt",
      "provenance": "bazi/data/sources/shen-feng-tong-kao.provenance.json",
      "disc": "bazi",
      "upstream_work": "神峰通考",
      "repo_path": "wiki/%E7%A5%9E%E5%B3%B0%E9%80%9A%E8%80%83",
      "url": "https://creativecommons.org/licenses/by-sa/4.0/deed.zh",
      "license_status": "declared",
      "license": "CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域）",
      "note": "维基文库站点页头 <link rel=\"license\"> 实测标注 CC BY-SA 4.0；单页若另有许可标注以该页为准。原作年代与页内注记见 provenance。"
    },
    {
      "source_file": "data/sources/shenfeng_tongkao_dz.dz.txt",
      "provenance": "bazi/data/sources/shenfeng_tongkao_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "神峰通考",
      "repo_path": "易藏/术数/神峰通考.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E7%A5%9E%E5%B3%B0%E9%80%9A%E8%80%83.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/wenwang_jinqianke_dz.dz.txt",
      "provenance": "liuyao/data/sources/wenwang_jinqianke_dz.provenance.json",
      "disc": "liuyao",
      "upstream_work": "文王金钱课",
      "repo_path": "易藏/术数/文王金钱课.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%96%87%E7%8E%8B%E9%87%91%E9%92%B1%E8%AF%BE.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/wuxing_dayi_dz.dz.txt",
      "provenance": "bazi/data/sources/wuxing_dayi_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "五行大义",
      "repo_path": "易藏/术数/五行大义.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E4%BA%94%E8%A1%8C%E5%A4%A7%E4%B9%89.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/wuxing_jingji_dz.dz.txt",
      "provenance": "bazi/data/sources/wuxing_jingji_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "五行精纪",
      "repo_path": "易藏/术数/五行精纪.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E4%BA%94%E8%A1%8C%E7%B2%BE%E7%BA%AA.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/yiin_dz.dz.txt",
      "provenance": "bazi/data/sources/yiin_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "易隐",
      "repo_path": "易藏/术数/易隐.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%98%93%E9%9A%90.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/yiin_dz.dz.txt",
      "provenance": "liuyao/data/sources/yiin_dz.provenance.json",
      "disc": "liuyao",
      "upstream_work": "易隐",
      "repo_path": "易藏/术数/易隐.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%98%93%E9%9A%90.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/yilin_buyi_dz.dz.txt",
      "provenance": "liuyao/data/sources/yilin_buyi_dz.provenance.json",
      "disc": "liuyao",
      "upstream_work": "易林补遗",
      "repo_path": "易藏/术数/易林补遗.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%98%93%E6%9E%97%E8%A1%A5%E9%81%97.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/yimao_dz.dz.txt",
      "provenance": "bazi/data/sources/yimao_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "易冒",
      "repo_path": "易藏/术数/易冒.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%98%93%E5%86%92.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/yimao_dz.dz.txt",
      "provenance": "liuyao/data/sources/yimao_dz.provenance.json",
      "disc": "liuyao",
      "upstream_work": "易冒",
      "repo_path": "易藏/术数/易冒.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%98%93%E5%86%92.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/yuan-hai-zi-ping.wikitext.txt",
      "provenance": "bazi/data/sources/yuan-hai-zi-ping.provenance.json",
      "disc": "bazi",
      "upstream_work": "淵海子平",
      "repo_path": "wiki/%E6%B7%B5%E6%B5%B7%E5%AD%90%E5%B9%B3",
      "url": "https://creativecommons.org/licenses/by-sa/4.0/deed.zh",
      "license_status": "declared",
      "license": "CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域）",
      "note": "维基文库站点页头 <link rel=\"license\"> 实测标注 CC BY-SA 4.0；单页若另有许可标注以该页为准。原作年代与页内注记见 provenance。"
    },
    {
      "source_file": "data/sources/yuanhai_ziping_dz.dz.txt",
      "provenance": "bazi/data/sources/yuanhai_ziping_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "渊海子平",
      "repo_path": "易藏/术数/渊海子平.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E6%B8%8A%E6%B5%B7%E5%AD%90%E5%B9%B3.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/yuzhao_dingzhen_dz.dz.txt",
      "provenance": "bazi/data/sources/yuzhao_dingzhen_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "玉照定真经",
      "repo_path": "易藏/术数/玉照定真经.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E7%8E%89%E7%85%A7%E5%AE%9A%E7%9C%9F%E7%BB%8F.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/zengshan_buyi.wikitext.txt",
      "provenance": "liuyao/data/sources/zengshan_buyi.provenance.json",
      "disc": "liuyao",
      "upstream_work": "增刪卜易（清·野鶴老人 著，李文輝 等編）",
      "repo_path": "wiki/%E5%A2%9E%E5%88%AA%E5%8D%9C%E6%98%93",
      "url": "https://creativecommons.org/licenses/by-sa/4.0/deed.zh",
      "license_status": "declared",
      "license": "CC BY-SA 4.0（转录/编辑贡献；古籍原作公有领域）",
      "note": "维基文库站点页头 <link rel=\"license\"> 实测标注 CC BY-SA 4.0；单页若另有许可标注以该页为准。原作年代与页内注记见 provenance。"
    },
    {
      "source_file": "data/sources/zengshan_buyi_dz.dz.txt",
      "provenance": "liuyao/data/sources/zengshan_buyi_dz.provenance.json",
      "disc": "liuyao",
      "upstream_work": "增刪卜易",
      "repo_path": "易藏/术数/增删卜易.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%A2%9E%E5%88%A0%E5%8D%9C%E6%98%93.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/zhouyi_shangzhan_dz.dz.txt",
      "provenance": "liuyao/data/sources/zhouyi_shangzhan_dz.provenance.json",
      "disc": "liuyao",
      "upstream_work": "周易尚占",
      "repo_path": "易藏/术数/周易尚占.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%91%A8%E6%98%93%E5%B0%9A%E5%8D%A0.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    },
    {
      "source_file": "data/sources/ziping_zhenquan_pingzhu_dz.dz.txt",
      "provenance": "bazi/data/sources/ziping_zhenquan_pingzhu_dz.provenance.json",
      "disc": "bazi",
      "upstream_work": "子平真诠评注",
      "repo_path": "易藏/术数/子平真诠评注.txt",
      "url": "https://raw.githubusercontent.com/garychowcmu/daizhigev20/master/%E6%98%93%E8%97%8F/%E6%9C%AF%E6%95%B0/%E5%AD%90%E5%B9%B3%E7%9C%9F%E8%AF%A0%E8%AF%84%E6%B3%A8.txt",
      "license_status": "unknown",
      "license": "",
      "note": "上游 garychowcmu/daizhigev20 志愿转录本；2026-11-20 实测 GitHub API /license 返回 404、仓库根目录无 LICENSE/COPYING/NOTICE，README 未声明许可条款。判定所需：上游明确授权条款、公有领域整理声明，或转录者对使用/署名方式的书面授权；在此之前授权状态记 unknown，不对外分发该转录本。"
    }
  ]
}
```

## 四、发布排除规则（L2 公开包边界）

### 4.1 代码许可与书证许可分开

- **代码**：本仓 `scripts/`、`engine/`、`rules/`、`core/`、`devkit/`、`kernel/` 等源代码
  与机械表实现，按根目录 `LICENSE`（MIT）发布；MIT 只覆盖本仓作者撰写的代码与自研数据表，
  **不延伸到任何书证转录本**。
- **书证**：`data/sources/` 下古籍转录/校点件的授权状态按本表逐份登记。两类许可不得互相
  替代：不能因为代码是 MIT 就推定转录本可自由再分发，也不能把书证渠道的 CC BY-SA 义务
  写进代码许可。

### 4.2 unknown 书源不进公开包

- 上表 **29** 份 `license_status=unknown` 的殆知阁志愿转录本，**一律不进 L2 公开发布包**；
  发布构建器按排除面 `data/sources/` 整目录剔除，包内不附带这些原文件。
- 11 份 `declared`（维基文库 CC BY-SA 4.0）转录本同样不随包附原文（`data/sources/` 整目录
  排除）；包内只保留机械表与回验指针，需要核对原文时回 L1 真源或上游页面。
- 任何 `unknown` 行在取得上游明确授权条款、公有领域整理声明或转录者书面授权之前，
  **不得**为了让门变绿或让包更全而改填 `declared`；不伪造合规状态。
- **机器可核规则**（不只文档说明）：构建期与发布面门禁双重扫描包内记录，在册 40 份
  转录本（unknown 29／declared 11）原文不得以任一信号混入——① 文件名命中登记
  `source_file`／provenance 文件名；② 包内件 sha256 命中登记原文（在盘字节哈希或
  provenance `sha256` 回退）；③ 包内文本归一化正文含登记原文前 40 字片段。命中即
  构建失败（rc≠0）并点名登记表条目。规则实现：`devkit/build_release.py`
  （`load_license_registry`／`build_protected_sources`／`scan_protected_sources`，
  构建流程内联拦截）；常驻门：`devkit/check_release_sources.py`（`--selftest` 负例
  自证）。清单唯一登记面即本文件机读 JSON 块；`data/sources/` 目录排除是前缀面兜底，
  三信号扫描是改名／夹带／片段残留的纵深拦截。

### 4.3 源码仓 unknown 书源处置建议（本轮不删）

- 源码仓内 29 份 unknown 转录本本轮**保留不删**：它们服务于书证逐字回验（AGENTS §二
  引文条），删除会破坏回验链；只在公开发布面排除。
- 后续处置路径（择一，且先在本表留痕登记）：
  1. 向上游 `garychowcmu/daizhigev20` 取得 LICENSE/授权条款或转录者书面授权，核定后
     改登 `declared`，注明许可标识与条款链接；
  2. 上游长期不答复时，评估以公有领域底本（四库本或维基文库已 declared 渠道）替换回验件，
     替换完成后再下线 unknown 件；
  3. 处置前继续保持「源码仓留存、公开包排除」的隔离状态；不得把 unknown 件搬进
     `data/rules/` 等随包目录。
- 核定前状态保持 `unknown`：**不得**为让门变绿或包更全而改填 `declared`（同 4.2）；
  原件在授权核定或替换下线完成前**不删除**，书证回验链不断。

