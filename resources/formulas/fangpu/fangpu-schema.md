# 方谱数据模型与 Schema（v1.0）

> 用途：定义「完整方谱」数据结构，供 `方谱_核心方谱.jsonl` 与 `方谱_核心方谱_清单.md` 统一执行。
> 建立日期：2026-10-03　｜　状态：v1.0　｜　服务：阶段3-6 全部方谱制作
> **硬规则**：本模型为唯一执行标准；子代理产出必须逐字段对照本文件；与现库字段的映射见第四节。

---

## 一、总则（每方必守）

1. **一个方谱 = 一个 JSON 对象（jsonl 一行）**；人类可读版 = 12 卡 markdown。
2. **四层永不混**：出处卡 / 原文卡 / 结构化整理 / 现代换算——分开存放，绝不合并。
3. **原文照录不改字**：`original_text` 一律取自一手清洗文本或仓颉蒸馏 `source_quote`，标 `original_text_status`。
4. **估量表述永不硬换算**：命中「少许/量用/半字/一拘/不拘多少/等分/一撮/一捻/随意」等，`normalized_amount_g` 置 null，`conversion_notes` 注明"原文为估量表述，不可换算"。
5. **换算先定方源朝代，非成书朝代**：《香乘》所辑宋方按宋制（北宋 1 两=40g / 南宋 ≈39.6g），明方按明制（1 两≈36.9g）。依据表：`04_知识库\单位换算依据.md`。
6. **"分"字按朝代处理**：宋方 1 分 = 0.1 钱 = 0.4g（十退制）；唐及以前 1 分 = 2.5 钱（相差 25 倍），必须核对方源再换算。
7. **能换算才填 `normalized_amount_g`**；无法唯一时给 `alternative_conversion` 备选 + 差异原因；不能换算也必须给「推定」说明并保留原文。
8. **百分比** = 该味换算克数 ÷ 本方全部可换算香材克数之和 ×100（保留 1 位小数）；不可换算香材不计入百分比、不参与总重。
9. **炮制三分**：【本草炮制】【香材修制】【该方实际处理】分别存放，无明确资料标"无直接原文记录"，不擅自补。
10. **现代推演必须单列**：`process_steps[].modern_adaptation` 与 `modern_process_notes` 内注明"此为现代制作建议，非古籍原文"。
11. **同名方不删不并**：同一方名多版本进 `variants[]` 版本树；标 相同/增加/减少/删除/剂量变化/工艺变化。
12. **出处精确到卷次/篇章**；能定位页码/叶码/HTML锚点/库内行号就保存到 `page_or_location`。

---

## 二、JSON Schema（jsonl 一行）

```jsonc
{
  // ===== 识别字段（32项映射，见第四节）=====
  "formula_id": "FP-001",                  // 方谱ID；同一古籍原方的多版本共用 formula_family_id 下不同 formula_id
  "formula_family_id": "g0019",            // 同名组 group_id（与方库_合并统一.jsonl 对齐）
  "formula_name": "江南李主帐中香",          // 通用方名
  "aliases": "鹅梨帐中香、鹅梨香",           // 别名，分号分隔
  "product_type": "帐中香（熏香·丸剂）",      // 香品类型，含剂型
  "source_type": "古代原方",               // 古代原方/古方异本/现代复原/现代改良/现代原创/现代整理
  "author": "宋·陈敬（辑）",               // 方源作者
  "dynasty": "宋末元初",                   // 方源朝代（非成书朝代！）
  "date_range": "约1270-1300",             // 可查则填
  "xiangxi": "F 古方复刻系",               // 13系分类沿用

  // ===== 卡1 出处卡 =====
  "source": {
    "formula_name_original": "江南李主帐中香",   // 原文方名（照录）
    "source_book": "《陈氏香谱》",
    "source_author": "陈敬",
    "source_dynasty": "宋末元初",
    "source_edition": "文渊阁四库全书本（GuWen 转写）",
    "volume": "卷二",
    "chapter": "",                        // 篇章
    "section": "",                        // 节
    "page_or_location": "陈氏香谱.txt:414-425",  // 页码/叶码/库内行号/HTML锚点
    "source_url": "https://github.com/lhw828/GuWen",
    "position_note": "卷二·香方·帐中香类首方"
  },

  // ===== 卡2 原文卡 =====
  "original_text": "江南李主帐中香　沉香一两【剉细如炷大】　蘓合香【以不津甆器盛】　右以香投油封浸百日爇之入蔷薇水更佳",
  "original_text_status": "已核验（本机一手清洗文本 vs 仓颉蒸馏 source_quote 一致）",

  // ===== 卡3 配伍卡（每味香材完整拆解）=====
  "ingredients": [
    {
      "name": "沉香",
      "aliases": "沉水香、蜜香",
      "original_amount": "一两",
      "original_unit": "两",
      "original_amount_full": "一两【剉细如炷大】",   // 含炮制标注的全文
      "normalized_amount_g": 40,                 // 估量表述=null
      "percentage": 100.0,                       // 相对可换算总量
      "conversion_method": "按北宋衡制，1两=40g",
      "conversion_basis": "1斤=16两、1两=10钱（高可信）；北宋1斤=640g",
      "conversion_source": "丘光明《中国古代度量衡》第十二章第二节；湘潭嘉祐年铜则",
      "conversion_confidence": "高",
      "alternative_conversion": "若按南宋634g/斤→39.6g；若按明590g/斤→36.9g",
      "conversion_notes": "方源为宋人香谱，取宋制；蘓合香无定量故不参与百分比",
      "ingredient_processing": "剉细如炷大",       // 本方实际处理
      "ingredient_preparation": "选沉水硬重者，忌火，入丸散后下",  // 前处理（本草/修制）
      "material_card_ref": "沉香"                  // 香材卡引用名
    }
  ],

  // ===== 卡4 换算卡（汇总）=====
  "conversion_summary": {
    "total_converted_g": 40,               // 可换算香材克数之和
    "unconverted_notes": "蘓合香无定量（未载），鹅梨/蔷薇水为介质不入粉重",
    "dynasty_basis": "宋（方源为宋人香谱，《陈氏香谱》宋末元初成书）",
    "conversion_global_notes": "本组同名方多版本并存，各版按本方源分别换算"
  },

  // ===== 卡5 炮制卡（三分，必分）=====
  "processing": {
    "medical_processing": "沉香：选沉水硬重者、忌见火、入丸散后下（雷公炮炙论等，见炮制库_炮制五书.md）",
    "incense_processing": "沉香：五书仅见药用记载，'忌见火''生磨'可迁移至合香打粉（炮制库·沉香条）",
    "formula_actual_processing": "本方实际处理：沉香剉细如炷大；蘓合香以不津甆器盛",
    "processing_steps": [
      {"sequence": 1, "method": "剉", "original_text": "剉细如炷大", "note": "沉香加工为细条如灯炷"},
      {"sequence": 2, "method": "容器", "original_text": "以不津甆器盛", "note": "苏合香用不渗水的瓷器盛放"}
    ]
  },

  // ===== 卡6 流程卡（8步，每步三标）=====
  "process_steps": [
    {"step": 1, "name": "香材处理", "original": "沉香剉细如炷大", "modern_reconstruction": "", "modern_adaptation": ""},
    {"step": 2, "name": "粉碎", "original": "", "modern_reconstruction": "", "modern_adaptation": ""},
    {"step": 3, "name": "配伍", "original": "", "modern_reconstruction": "", "modern_adaptation": ""},
    {"step": 4, "name": "调和", "original": "", "modern_reconstruction": "", "modern_adaptation": ""},
    {"step": 5, "name": "成型", "original": "", "modern_reconstruction": "", "modern_adaptation": ""},
    {"step": 6, "name": "干燥", "original": "", "modern_reconstruction": "", "modern_adaptation": ""},
    {"step": 7, "name": "窨藏", "original": "", "modern_reconstruction": "", "modern_adaptation": ""},
    {"step": 8, "name": "保存", "original": "", "modern_reconstruction": "", "modern_adaptation": ""}
  ],
  "process_original_only": true,           // true=古籍仅记载了这些步骤，其余不补
  "modern_process_notes": "【现代制作建议】……（注明非古籍原文）",

  // ===== 卡7 现代规格卡（100g/500g/1kg 三档）=====
  "modern_specs": {
    "basis": "按原方换算比例（可换算香材）等比缩放；估量/介质材料另注",
    "spec_100g": {"ingredients": [{"name": "沉香", "g": 100}], "note": "…"},
    "spec_500g": {"ingredients": [{"name": "沉香", "g": 500}], "note": "…"},
    "spec_1000g": {"ingredients": [{"name": "沉香", "g": 1000}], "note": "…"}
  },

  // ===== 卡8 版本卡（版本树）=====
  "variants": [
    {
      "variant_id": "v1", "variant_name": "陈氏香谱·本传",
      "source": "《陈氏香谱》卷二", "formula_id": "F0020",
      "changes": [], "status": "基准版",
      "note": "沉香一两剉细如炷大+蘓合香，投油封浸百日"
    },
    {
      "variant_id": "v2", "variant_name": "香乘·本传", "source": "《香乘》卷十四", "formula_id": "F0341",
      "changes": ["剂量变化", "文字差异"], "status": "并列保留",
      "note": "苏合油以不津磁器盛；'入蔷薇水更佳'同"
    }
  ],

  // ===== 卡9 复原卡 =====
  "modern_reconstruction": {
    "exists": false,                       // 是否有现代复原
    "original_basis": "",                  // 原始依据（古籍卷次）
    "reconstructor": "",                   // 复原作者
    "reconstruction_source": "",           // 复原来源（URL）
    "changes": []                          // 复原变化：增/减/调
  },

  // ===== 卡10 改良卡 =====
  "modern_modification": {
    "exists": false,
    "changes": []                          // 明示改了什么：新增/减少/调整
  },

  // ===== 卡11 证据卡 =====
  "evidence": {
    "level": "A",                          // A古籍原文直接可核验 / B有版本差异 / C后世引用 / D现代复原 / E现代改良
    "notes": "三书互见（陈氏/香乘/洪刍），原文与一手清洗文本一致",
    "cross_reference": "《香乘》卷十四；《陈氏香谱》卷二；《香谱》（洪刍）卷下"
  },

  // ===== 卡12 来源链卡 =====
  "source_chain": [
    {"hop": 1, "entity": "《陈氏香谱》卷二（GuWen 一手清洗文本）", "location": "陈氏香谱.txt:414-425", "url": "https://github.com/lhw828/GuWen", "note": "原文照录"},
    {"hop": 2, "entity": "仓颉蒸馏 candidates/formulas-1-3.md", "location": "cs2-020", "url": "03_仓颉蒸馏\\books\\chen-shi-xiang-pu\\candidates\\formulas-1-3.md", "note": "结构化解"}
  ],

  // ===== 质控字段 =====
  "evidence_level": "A",                   // 与 evidence.level 冗余（32项兼容）
  "modern_reconstruction_flag": false,
  "modern_modification_flag": false,
  "modern_original": false,                // 是否现代原创
  "validation_status": "已核验原文",         // 已核验原文/【待考】/【来源待核】/【疑似推演】
  "validation_notes": "一手文本+仓颉蒸馏双重核验通过",
  "aroma_profile": "沉香清甜，带梨汁果香（香气描述仅依据香材性质，非古籍原文）",
  "historical_notes": "宋人香方，李后主帐中之香；黄庭坚有《帐中香二首》",
  "variant_notes": "同名多版本：陈氏4方/香乘4方/洪刍1方",
  "research_notes": ""
}
```

---

## 三、12 卡模板（人类可读 markdown 版）

每个方谱在《方谱_核心方谱_清单.md》中的呈现结构（子代理必须照此版式）：

```markdown
## 【方谱·方名】formula_id
### 卡1 出处卡
| 字段 | 值 |
### 卡2 原典原文（照录，不改字）
> 引文……
核验状态：……
### 卡3 配伍卡（材料拆解）
| 香材 | 原始用量 | 原文全文 | 换算g | 百分比 | 前处理 | 本方处理 | 换算依据 |
### 卡4 换算卡
主换算 / 备选 / 依据 / 可信度 / 备注
### 卡5 炮制卡（三分）
【本草炮制】【香材修制】【该方实际处理】+ 炮制步骤表
### 卡6 制作流程（8步）
| 步骤 | 【原典】 | 【现代复原】 | 【现代适配】 |
### 卡7 现代生产规格（100g/500g/1kg）
### 卡8 版本树（同名方比较）
| 版本 | 来源 | 材料增减/剂量/工艺变化 | 状态 |
### 卡9 现代复原（有则详列来源链）
### 卡10 现代改良（明示改了什么）
### 卡11 证据等级
A/B/C/D/E + 理由
### 卡12 来源链
方→古籍→作者→朝代→卷次→篇章→原文→原始数字→换算依据（每步URL）
```

**术语说明（面向小白，自然融入）**：如"窨藏"在本方指密封静置让香气融合（古籍原文用字，见卡6）。

---

## 四、与现有 jsonl 字段映射（32 项）

| 本模型字段 | 现库字段（方库_结构化/合并统一） | 映射说明 |
|---|---|---|
| formula_id | formula_id | 沿用；方谱新条目用 FP- 前缀 |
| formula_family_id | group_id | 同名组 |
| formula_name | 方名 | 对齐 |
| aliases | 别名 | 对齐 |
| product_type | 香品类型 | 对齐 |
| source_type | 来源类型 | 对齐 |
| author / dynasty / date_range | 作者 / 年代 /（无） | date_range 新增 |
| source_book | 原始来源 / 出处 | 取书名级 |
| source_edition | 版本说明 | 结构化库有；合并库需回填 |
| volume / chapter / section / page | 卷次 / 原文位置 | 合并库缺卷次，需回填 |
| source_url | 来源URL | 合并库缺1200条，需回填 |
| original_text | 原文引用 / 原文 | 照录 |
| ingredients[].name | 香材[].名 | 对齐 |
| ingredients[].original_amount/unit | 原始用量/原始单位 | 对齐 |
| ingredients[].original_amount_full | 原始用量全文 | 结构化库有 |
| ingredients[].normalized_amount_g | 克数 | 对齐 |
| ingredients[].percentage | 百分比 | 对齐（口径：可换算总量） |
| ingredients[].conversion_*（6项） | （无） | **新增**，按单位换算依据.md |
| ingredients[].ingredient_processing | 香材[].【】内炮制标注 | 从原始用量全文拆出 |
| ingredients[].ingredient_preparation | 炮制库 | 引用炮制五书 |
| mixing_sequence…usage（方级工艺） | 制法/炮制/修制/窨藏/成型/干燥/保存/使用方式 | 从"制法"文本解析进 process_steps |
| original_process | 制法 | 照录原文工艺 |
| modern_adaptation_process | （无） | **新增**，现代适配 |
| aroma_profile | 香气描述 | 对齐 |
| evidence_level | （无） | **新增** |
| modern_reconstruction/modification | （无） | **新增** |
| validation_status | 可靠性 | 升级为质控标记 |
| historical_notes / variant_notes / research_notes | 备注 | 拆分 |

---

## 五、子代理执行检查清单（自检必过）

- [ ] 12 卡齐全，字段与 Schema 一致
- [ ] original_text 与一手文本逐字一致（含繁体/异体字不改）
- [ ] 估量表述未硬换算（normalized_amount_g=null + 注明）
- [ ] 百分比与换算克数自洽（抽查重算）
- [ ] 炮制三分已分，无资料处标"无直接原文记录"
- [ ] 现代推演均标【现代制作建议】非古籍原文
- [ ] 出处含卷次+原文位置+来源URL
- [ ] 同名组各版本已进 variants 版本树
- [ ] 每方 evidence_level 已定并有理由
- [ ] 核心香材引用香材卡名（material_card_ref）
