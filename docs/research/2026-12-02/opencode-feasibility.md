# 电商 AI 图片/视频平台：技术可行性与成本研究

- 研究日期：2026-12-02；纯研究文档，不含实现代码，不构成报价或承诺。
- 定位假设（调研假设）：首批面向国内中小电商/代运营，兼顾跨境；多品类、低预算、需批处理与人工审核。
- 方法：只查官方一手来源，逐项核实能力/地区/权限/商用/数据保留/价格；未登录、未注册、未购买、未做付费生成，未做效果或速度实测，故不宣称任何模型优劣。网页产品能力≠API 支持，凡列出均在对应 API 文档中核实。无法核实处标注**待确认**；引用访问日期均为 2026-12-02。

## 一、总体结论

可行。上传商品图与信息→智能体产出主图/场景图/详情/短视频→批处理→审核→导出，链路可由现有云 API 拼成：图像编辑、多图融合、局部重绘、扩图、去水印、抠图与背景合成、多参考图主体一致性、图生视频（首帧/首尾帧/多参考）、TTS、ASR 字幕、图像翻译、确定性拼装与模板混剪均有官方接口。

但生成式环节不确定：包装文字、价格、资质、Logo 会被改写；真人肖像有额外限制；计费口径分张/秒/Token/字符；失败与审核是否计费各家不同。**首版骨架应是"确定性排版+原图合成保证包装文字，生成式环节全部人工审核"**，模型以自有同商品测试集实测后定主/备供应商。

## 二、能力成熟度（分级：A=API 明确支持；B=支持但受地域/权限/模型限制；C=需自建组合）

**1. 图像编辑（A）。** 阿里百炼万相 2.1 图像编辑：扩图、去文字水印、风格迁移、指令编辑、mask 局部重绘、修复、超分、上色、线稿/涂鸦；异步轮询，结果 URL 24h（需转存 OSS）；仅成功计费；内容安全拦截；该文档仅适用华北2（北京）；去水印有版权风险提示[1][2]。千问图像编辑：1-10 张多图输入、n≤6 输出、改图中文字、增删物体、风格迁移、主体一致性、seed/negative_prompt/watermark，PNG 输出，官方语言仅中英[3]。火山 Seedream：文生图/单图/多图、多图融合（≤10 或 14 张）、编辑、**图层拆分**、**原生 RGBA 透明 PNG**、组图、富文本 OCR，1K-4K[4][5]。腾讯混元生图+多轮生图（≤100 轮）、参考图、超分、**默认加"图片由 AI 生成"水印（LogoAdd=1）**、**默认并发 1**、仅广州地域；官方称混元正迁移 TokenHub，原平台不再新增能力/新购[6][7][8]。

**2. 抠图（A，需比价）。** Photoroom：Background Remover 与 Image Editing API v2（x-api-key），含背景替换/阴影/光照、Ghost Mannequin、Flat Lay、AI Expand、Product Video、Visual QA；SOC 2 Type 2 + GDPR；**1 次编辑=5 次抠图额度**，Sandbox 免费带水印，**数字单价待确认**[9][10]。Adobe Photoshop API v2 含 Remove background、Autocrop，**价格待确认**[11]。亦可走 Seedream 透明 PNG/图层拆分或千问透明通道[3][4]。

**3. 背景合成与 4. 局部编辑（A+C）。** 生成式可做场景/背景更换（万相扩图与重绘、Seedream 编辑、Adobe Generative Fill/Expand、Seedance 参考）[1][2][4][11]；**确定性合成（自建）**：抠图后贴模板底图+阴影/色温+固定品牌层，保证包装文字不变。局部编辑用 mask（白=可编辑、黑=保留）或交互标记，视频侧用 Seedance 视频编辑、万相 vace、Runway Aleph[1][2][3][4][11][12][13]。

**5. 商品身份保持（B，非像素级保证）。** 手段是多参考图+主体一致性+seed+保留原图+分层/透明通道后确定性叠加；Seedance 支持全模态参考，但**不支持直接上传含真人人脸的参考素材**，替代方案为预置虚拟人像、同账号原始产物 30 天、已授权真人素材入库[12][22]；Veo 有 personGeneration 与 allowlist 限制[14][16]；Runway 默认审核[13]。**无任何官方像素级一致性承诺，本次未实测**；包装硬信息必须原文叠加+人工审。

**6. 图生视频（A）。** 火山 Seedance 2.0/2.5：文生/首帧/首尾帧/全模态参考/编辑/延长/原生音频/联网搜索/草稿模式，480p-4K、24fps、4-15s（2.5 为 4-30s），异步任务+轮询/Webhook，返回 usage.completion_tokens[4][12]。万相：文生、首帧、首尾帧（kf2v）、参考视频、视频编辑，480P-1080P[1]。Veo 3.1：文生/首帧/首尾帧/参考/延长/编辑/升频，4/6/8s，sampleCount 1-4，720p-4K，可选音频，安全过滤可能拦截[14][16]。Runway 聚合 Gen-4.5、Kling、Seedance、Veo、WAN 等并提供成片 recipes[12][13]。**Kling 官方文档为 SPA，本次仅核实页面存在与"3.0 系列开放 API"字样，端点/参数/地域/单价/数据保留均待确认**[17]；**腾讯混元视频 API 未核实→待确认**[8]。

**7. 关键帧：**首尾帧与 role 引用各模型上限不同；注意 Runway 官方明确分镜时间点是"给模型的指令，非逐帧精确编辑点"[12]。

**8. TTS（A）。** 百炼 CosyVoice/Qwen3-TTS 等按字符计费，支持声音复刻[1]；Adobe TTS 语音目录[11]；Runway 聚合 ElevenLabs（按 50 字符/credit）[13]。TTS 与视频生成是独立计费环节。

**9. 字幕（A+C）。** 无单一"字幕 API"：ASR（百炼 Fun-ASR/Paraformer、qwen3-asr）→时间轴→SRT/ASS；Adobe TLS 可直接产出 captions；Seedance 生成有声视频但不保证字幕；确定性字幕建议自建烧录。**准确率未实测**。

**10. 多语言（B）。** 千问官方仅中英，其他语言"可试但效果不确定"[3]；有图像翻译 qwen-mt-image（0.003-0.004 元/张）[1]；Adobe TLS 支持多语言转写/配音+口型同步[11]；Runway 有译音配音[13]。跨境合规不因 API 多语言而消失，文案仍需人工校对。

**11. 视频拼装（C+A）。** 裁剪/转场/字幕烧录/混音用确定性引擎即可（官方亦以 FFmpeg 转码）；Adobe Dynamic Graphics Render 基于 After Effects 模板，**明确非生成式**，单次≤500 变体、异步、可取消[11]；Runway recipes（product_ad/product_swap/product_ugc/ad_localization）独立计费[13]。**模板混剪与生成视频成本结构不同，须分开核算。**

## 三、受控智能体流程

状态机每节点可暂停/恢复/重试/回滚并留审计：

1. **事实卡**：抽取 SKU、卖点、价格、资质、禁用词、品牌规范、素材授权、渠道/比例/语言，人工确认，标注"不可改写字段"（包装文字/价格/资质/Logo）。可用视觉模型或 OCR 辅助，输出必须人工校对。
2. **创意脚本**：主图/场景图方案、详情结构、分镜与 TTS/字幕/多语言文案；**在此设定预算与重试上限**。
3. **确认门控**：事实卡+创意+预算+导出规格未确认不产生付费调用。
4. **执行**：异步队列，节点级幂等任务；生成式调用+确定性合成/排版/拼装+TTS/ASR；进度用轮询或 Webhook（火山 Webhook、Adobe I/O Events、Runway 任务状态）[4][11][13]。
5. **质检**：自动+人工双轨——包装/价格/资质与原文 diff、品牌合规、比例分辨率、水印、安全结果、字幕时间轴、音画同步。
6. **审核导出**：approve/reject/re-edit；导出图片、分层、视频+字幕+封面+素材包，保留版本溯源。

工程控制要点：
- **预算上限**：按 SKU/批次/用户/月多级额度，先估价再预扣后结算。
- **重试上限**：区分可重试（限流/超时/5xx）与不可重试（参数/安全/授权）；**安全拦截不应盲重试**；火山审核失败不计费而 Runway 审核生成仍计费，须按供应商分别建模[4][8][13]。
- **幂等防重复扣费**：提交前落库+幂等键+唯一约束；火山批量推理同 object-key 仅保留一个活跃任务并返回原任务 ID[20]；混元以 RequestId 对账[8]；Runway 用 task id 与成本元数据[13]。
- **失败恢复**：每节点 checkpoint 输入/输出/产物 URI，从失败节点续跑，子任务隔离。
- **状态映射**：统一 PENDING/RUNNING/SUCCEEDED/FAILED/CANCELLED/THROTTLED/EXPIRED；429/503 退避，THROTTLED 视为 PENDING[13]。
- **并发对齐**：混元生图默认 1 并发；Seedream 有 IPM 限流；火山批量 10B token/日；Runway 分级并发+autobilling[4][6][12][20]。
- **供应商切换**：统一 Provider Adapter 抽象（生成图/编辑图/抠图/图生视频/TTS/ASR/渲染），标准化请求响应，per-provider 限流与错误映射，主备切换；**产物必须立刻转存自有对象存储**（各家 URL 24h 或 24-48h 过期）[1][2][3][12][13]。
- **版本溯源**：asset_id/version、父子关系、prompt/模型/参数/seed/供应商/任务 ID、输入授权记录、哈希；支持 Content Credentials 的场景保留（Adobe CAI、Google AI Content Detection）[11][16]；支持删除与回滚。

## 四、SaaS 必备功能（与风险对应）

- **租户/权限**：多租户隔离，owner/admin/operator/reviewer/viewer，**审核人≠操作人**。风险：越权与无分权。
- **品牌库**：色/字体/Logo/话术/禁用词/资质/模板分版本，与商品事实分层。风险：品牌元素被生成式改写。
- **素材库**：标签、授权范围、去重、色彩管理、引用与副本策略。风险：过期 URL、无授权素材、PII。
- **对象存储**：自有桶；用短时效签名 URL 给供应商，商家原图不公开；生命周期与冷热分层；原图与产物分区。风险：公网暴露、URL 过期丢件。
- **任务队列**：重试/死信/幂等/进度/取消（火山可取消排队仅限 queued）[19]。风险：重复提交重复扣费、无上限重试烧钱。
- **额度计费**：统一 credit，预扣结算，按供应商成本归集，账单对账，Runway request tags 归因[13]。风险：照搬供应商价导致亏损与涨价传导。
- **审计**：谁/何时/改了什么/用了哪个模型/花了多少/审核记录，append-only。
- **隐私删除**：数据最小化、删除权（火山 Files API 支持 1-30 天自动过期与删除）[18]、保留期、DPA、跨境评估。**各供应商是否用于训练/保留多久/地域/退出机制需书面核实→待确认**（阿里百炼官方称不用于训练、AES-256、SOC 2[21]）。
- **密钥隔离**：key 不下发前端，按租户/环境分 key，secret manager，轮换吊销，服务端 OAuth S2S，不落日志不进 prompt。
- **内容风控**：输入+输出双审，叠加自有品类白名单/版权/虚假宣传/真人未成年人规则；审核失败设重试上限；按法规加 AI 生成标识（混元默认水印、各家 watermark、CAI）。
- **授权记录**：商品图/品牌/字体/肖像/声音/音乐的来源与授权范围（跨境、合成、二次创作、投放）；去水印仅限合法用途。

## 五、成本模型

`任务真实成本 = 生成费 + 确定性渲染费 + 语音字幕费 + 人工审核 + 存储带宽 + 重试与失败内部成本 + 合规运维分摊`。不承诺收益或月费。

- **图片**：`C_img = Σ输入图×c_in + Σ成功输出图×c_out`（按分辨率/档位）；失败不计费的供应商（阿里、火山、腾讯）与计费口径不同；**成功重试等于新的成功输出，再次计费**；n 参数直接放大输出成本；Runway 审核失败仍计费[1][2][3][4][8][13]。
- **视频（按成功秒数）**：`C_vid = 成功秒数×p_sec(分辨率/音频/档位) + 输入参考量×p_in + 最低用量`。火山按 Token×单价，估算 `(输入+输出时长)×宽×高×帧率/1024`，以返回 usage 为准；阿里按成功秒数；Veo 官方价格表单位为 `$X / 1 count`，**"count"是秒还是片本次未能确认→待确认**；Kling 单价待确认[4][6][12][13][14][15]。凡按 token/片计价的，先换算成成功秒数再乘，同时保留原始口径字段做对账。
- **重试率 r**：`C = C_success×(1+r_成功重试) + C_审核计费失败`；不可重试失败只计内部成本；最坏预算为 max_attempts×单次成本；安全拦截重试收益低。
- **人工审核**：`items×分钟/件×时薪`，事实一致性审核与画质审核分开计；自动 QA 只降低抽检率，不能取消人工。
- **存储带宽**：`GB月×单价 + 出网GB×单价 + 请求费`，含多版本保留与冷热分层；供应商托管存储另有计费（火山托管 20GB、默认 7 天）[18]。
- **模板混剪 vs 生成视频**：前者成本≈模板摊销+渲染次数+计算+存储，无 token/秒计费、可复现、审核量小，但模板库与多比例适配前置投入大；后者成本≈成功秒数单价+参考输入+重试+筛选+合规，非确定性导致重试与审核量高；Adobe Reframe 类确定性重构图是低成本替代[11]。

**已核实价格锚点（2026-12-02 官方页原文，非本文测算，价格会变）**：
- 阿里百炼：万相文生图 0.04-0.20 元/张，图像编辑 0.14 元/张；千问编辑 0.02 输入+0.18/0.25/0.5 输出；万相视频 480P 0.24 元/秒、720P 0.70 元/秒；Qwen3-TTS 0.8 元/万字符，CosyVoice 约 1-2 元/万字符；Batch 半价[1]。
- 火山方舟：Seedream 4.0 0.20、5.0-flash 0.12、5.0-pro 0.30/0.60、5.5 0.13/0.23/0.52 元/张；Seedance 2.0 480p/720p 46/28、1080p 51/31、4K 26/16 元/M token（含/不含输入视频），fast 37/22，mini 23/14，仅成功计费；批量与低优约 50%[4]。
- 腾讯混元生图：后付费 0.5 元/张，资源包 400 元/1000 张起，首次 50 张免费，并发包 500 元/并发/天，失败不计费[8]。
- Google Veo 3.1：$0.40（含音频 720p/1080p）、$0.60（4K）、纯视频 $0.20/$0.40；Fast/Lite 更低[14]。
- Runway：1 credit=$0.01；Gen-4 Turbo 5 credits/s、Gen-4.5 12/s、Veo 3.1 20-40/s、Kling 3.0 9-13/s；**Kling 4.0 的 8 折活动截至 2026-11-30 UTC，本报告日期已恢复表价，须按现价核对**[13]。
- Photoroom 与 Adobe 数字单价**待确认**[9][10][11]。

**纯示例（非供应商报价，仅演示公式）**：每 SKU 4 张图@0.2 元 + 5 秒视频@0.5 元/秒 + TTS 100 字 + 审核 2 分钟@30 元/小时 + 10MB 留存，重试率 0.3，则 `(0.8+2.5)×1.3 + 1.0 + 0.02 + c_tts ≈ 5.31 + c_tts 元`。**纯示例，非供应商报价。**

## 六、8-12 周 MVP

假设：1 PM + 1 前端 + 2 后端 + 1 AI/DevOps + 1 QA/审核 + 兼职设计；已有云账号；先千 SKU 级；外部依赖≥1 图片主供+1 抠图合成+1 视频主供+1 备供、对象存储、队列与 DB、secret manager、ASR/TTS、模板引擎、审核工位；跨境与授权口径需法务确认。以下为估算非承诺。

**P0（8 周，首版必须）**
- 上传+事实卡抽取+人工确认；商品图签名 URL 安全转存。
- 主图与场景图：原图确定性合成+生成式背景（主备图片 API）+包装文字/价格/资质/Logo 确定性叠加。
- 抠图、背景合成；短视频：图生视频（首帧/可选首尾帧）+TTS+确定性字幕+模板拼装（双路径）。
- 批处理+异步队列+重试与预算上限+幂等防重复扣费+进度回调+断点恢复+Provider Adapter 主备切换。
- 质检与人工审核、导出、资产版本溯源、审计、额度计费、授权记录、隐私删除、内容风控、key 隔离（最小版）。
- 验收：单 SKU 端到端出片并审核导出；断点续跑；重试不重复扣费；事实字段零改写；批处理成功率与成本可查。

**P1**：详情内容生成；多语言与图像翻译+人工校对；高级局部编辑/图层导出；多参考图与关键帧控制；成本看板与多级预算；多比例模板适配；细化 RBAC 与品牌库版本；抽检转全量 QA。

**P2**：授权真人与虚拟人像；视频编辑/延长/升频；数字人口播（待核实）；投放素材闭环（不推荐首版全自动投放）；垂直小模型精调（首版不训练大模型）；行业模板市场。

**阶段门**：G1 事实卡与合规口径签字；G2 同商品测试集评测通过；G3 幂等/重试/预算/审计验收；G4 审核/隐私删除/key 隔离验收；G5 小流量灰度→成本对账→放量。

## 七、中立选型与同商品测试集评测

原则：不预设赢家，不做无实测的效果或速度结论；用同一批真实商品（复杂包装文字、Logo、透明反光、小字、多 SKU、跨境多语言）做 A/B；主备双供+Adapter+成本对账。**Kling 具体 API 未核实前不应列为生产主供；混元视频待确认；混元图片注意 TokenHub 迁移、并发 1、默认 AI 水印；Seedance 有真人脸限制；注意地域差异。**

评测维度（各 1-5 分并保留失败样例，每 SKU 同 prompt/同参考/同预算）：
1. 商品身份与事实一致性：颜色/材质/形状/配件漂移，包装文字/价格/资质/Logo 是否被改。
2. 包装文字与 OCR：中英及多语言小字、条码、二维码、字体。
3. 编辑可控性：mask 精度、指令遵循、negative_prompt、seed 复现、结果重复性。
4. 抠图质量：边缘、半透明、阴影、反光；合成后色温一致。
5. 视频时序：闪烁、主体漂移、背景稳定、首尾帧衔接、比例分辨率、音画同步。
6. 音频字幕：TTS 自然度与多语言、ASR 错误率、字幕时间轴、口型。
7. 合规安全：拦截准确率与误伤、真人/商标/版权、AI 标识、审核失败是否计费。
8. 可靠性：任务成功率、重试率与失败类型、限流、幂等、URL 过期、回调与恢复。
9. 成本结构：单张/单秒/参考输入/最低用量/账单误差，以及重试后的真实成本。
10. 地域权限与数据：可用地域、allowlist、授权、保留与删除、是否训练、跨境、DPA、key 隔离。
11. 运营体验：模板、批量、导出格式、分层、SDK/OpenAI 兼容、文档可验证度。

## 八、引用（官方一手；访问日期 2026-12-02；需核实项标注待确认）

[1] 阿里云百炼·模型调用价格：图像/视频/语音计费公式、单价、免费额度、Batch 半价、地域差异、生成失败不计费。https://help.aliyun.com/zh/model-studio/model-pricing
[2] 阿里云百炼·万相 2.1 图像编辑：功能列表、mask 规则、异步 task_id、结果 URL 24h、仅成功计费、仅华北2、去水印版权提示。https://help.aliyun.com/zh/model-studio/wanx-image-edit
[3] 阿里云百炼·千问图像编辑：1-10 图输入、n≤6、文字编辑、主体一致性、参数、PNG、官方中英、北京+新加坡。https://help.aliyun.com/zh/model-studio/qwen-image-edit-guide
[4] 火山方舟·模型价格：Seedream/Seedance 单价、token 估算公式、仅成功计费、批量与低优 50%。https://docs.volcengine.com/docs/zh/ark/model-pricing.md
[5] 火山方舟·Seedream 图片生成：多图融合、图层拆分、RGBA、OCR、分辨率、水印、OpenAI 兼容。https://docs.volcengine.com/docs/zh/ark/image-generation-tutorial.md
[6] 腾讯云·混元生图产品与多轮对话生图：ChatId、≤100 轮。https://cloud.tencent.com/document/product/1729/110428
[7] 腾讯云·提交混元生图任务：异步、仅广州、默认并发 1、参数、参考图、默认 AI 水印、违规错误码。https://cloud.tencent.com/document/product/1729/105969
[8] 腾讯云·混元生图计费：50 张免费、0.5 元/张、资源包、并发包、失败不计费、迁移 TokenHub；混元视频待确认。https://cloud.tencent.com/document/product/1729/105925
[9] Photoroom·API：编辑/抠图/场景/阴影/QA、SOC2+GDPR、计费按图、1 编辑=5 抠图、数字单价待确认。https://www.photoroom.com/api
[10] Photoroom·API 定价页：套餐结构，具体数字待确认。https://www.photoroom.com/api/pricing
[11] Adobe Firefly Services：Firefly/Photoshop/AV/Creative Production/Content Tagging；Photoshop v2 去背；Generative Fill/Expand；DGR 非生成式 MOGRT ≤500 变体；TLS 字幕与配音；CAI；价格页未核实→待确认。https://developer.adobe.com/firefly-services/docs/guides/
[12] 火山方舟·Seedance 视频生成：异步任务、状态、mp4/mov、usage token、能力矩阵、时长比例、水印、24h URL。https://docs.volcengine.com/docs/zh/ark/video-generation-tutorial.md
[13] Runway Dev：API/模型/价格/输出/上线/moderation；credit=$0.01、按秒与按张、输出 24-48h 过期、审核生成计费、Kling4 促销已到期。https://docs.dev.runwayml.com/
[14] Google Cloud·Veo 文生视频：时长 4/6/8、sampleCount 1-4、720p-4K、personGeneration。https://cloud.google.com/vertex-ai/generative-ai/docs/video/generate-videos-from-text
[15] Google Cloud·价格：Veo 各档单价，`$X / 1 count` 计费单位待确认。https://cloud.google.com/vertex-ai/generative-ai/pricing
[16] Google Cloud·Responsible AI：安全过滤、错误提示、儿童与真人限制、Content Credentials。https://cloud.google.com/gemini-enterprise-agent-platform/models/video/responsible-ai-and-usage-guidelines
[17] 可灵开放平台：SPA 仅核实页面与"3.0 系列开放 API"字样，端点/价格/地域/数据待确认。https://app.klingai.com/cn/dev/document-api
[18] 火山方舟·Files API：上传检索删除、512MB/2GB、20GB 托管、1-30 天过期、免费。https://docs.volcengine.com/docs/zh/ark/file-api.md
[19] 火山方舟·取消或删除视频任务：queued 可取消，终态仅删记录。https://docs.volcengine.com/docs/zh/ark/cancel-or-delete-video-generation-tasks-api.md
[20] 火山方舟·批量推理：50% 价格、10B token/日、幂等 object-key、SNS 回调、不含批量视频、精调能力。https://docs.volcengine.com/docs/zh/ark/batch-inference.md
[21] 阿里云百炼·安全合规：SOC 2、不用于训练、AES-256、具体保留期待确认。https://help.aliyun.com/zh/model-studio/data-security
[22] 火山方舟·Seedance 肖像素材：不支持直传真人脸、虚拟人像、同账号 30 天、授权素材。https://docs.volcengine.com/docs/zh/ark/seedance-portrait-asset-guide.md

**说明**：价格均为访问日官方原文摘录，非测算、非承诺、非长期有效；示例数字已标注；未核实项标待确认；未做付费生成或实测；未登录购买；未输出任何密钥；仅写本文件，不提交 git。Kling、混元视频、Adobe/Photoroom 单价、Veo 计费单位、数据保留与商用条款须在开工前用官方控制台与法务文本再次书面核实。
