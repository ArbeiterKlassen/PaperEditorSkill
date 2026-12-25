# PaperEditorSkill 兼容性实验｜作者选择大纲，独立核查结构

本实验提供可选的章节提案和只读比对。运行前由作者选择候选并说明理由。它不会改稿、代替投稿检查或赋予交付许可。直接从仓库根目录运行，原有写作流程无需更改。

## 使用

运行环境为 Python 3.12 标准库。下面的例子使用 Bash。

```sh
bash scripts/validate.sh
python3 experiments/outline/test_outline.py -v

p=experiments/outline/outline.py
python3 "$p" conference short
python3 "$p" conference short --choose conference/standard --reason "作者要求保留独立对比章节" --tex assets/templates/paper-skeleton.tex
python3 "$p" report full --choose report/documented --reason "保留附录以便复核" --tex assets/templates/report-academic-skeleton.tex
# 以下预期退出 1。原稿第 27 行多出独立的相关工作，需作者决定是否合并。
python3 "$p" conference short --choose conference/compact --reason "试排短稿" --tex assets/templates/paper-skeleton.tex
```

短稿与常规篇幅由作者按目标要求指定，不设统一页数阈值。unknown 可先列候选。两份示例只比较一级标题。会议示例借用通用论文骨架，不代表任何会议合规要求。合并相关工作不能删掉文献或对比，简报省略附录也需复核材料去向。作者可拒绝全部候选，继续使用原模板。

## 可运行契约 v1

- profiles/*.json 为受信目录的声明文件。outline.py 的 registry 是可执行 schema，拒绝未知字段、重复 JSON 键、重复插件或变体 ID、符号链接清单、非法标题和未知版本。任一清单无效则整体停止。必填 schema 固定 outline/1，id 为小写字母开头、其余小写字母数字或连字符、最长 40，version 为三段非负整数，kind 为 conference 或 report，variants 为非空数组。每项含 id、when（full 或 short）、why（理由）、titles（有序非空唯一标题列表）。标题及理由限可打印且首尾无空白的 1–200 字符，标题另禁 TeX 花括号、反斜线和百分号。
- 增加同类插件只需新增不同 id 的 JSON。新增文种与解析方式需宿主评审。协议不兼容升级另开 outline/2，旧宿主拒绝。插件版本独立，建议修正文案升 patch、加候选升 minor、改变角色含义或删除候选升 major。版本及原始字节 SHA-256 同时留档，任何变更重审。
- 输入 kind 与 length，只对同类候选按 when 等值标记 matches，按文件名和声明顺序列出理由，无隐式赢家。--choose 插件名/变体名 与 --reason 记录人工意向，可逆选。CLI 无身份认证，不能证明操作者身份。仅选定后可给 --tex 一个 UTF-8 文件。清单不接收正文，无命令执行、网络、路径参数、策略写入或正文写入能力。Python 宿主读取清单及用户指定文件，只向标准输出写 JSON，错误走标准错误。受信本地使用，未实现操作系统沙箱或资源限额。
- 输出 outline-result/1 含输入、所有候选及版本摘要、选择及理由。可选 comparison 含 rule、file、sha256、command、1 起算行号、实际标题、缺项与多项。顺序差异直接比对候选 titles 与 headings。缺项没有源行号。退出 0 表示列出、选择或 MATCH，1 表示 DIFF 或 UNRESOLVED，2 表示调用或输入错误。release 始终 NOT_EVALUATED。
- compare 独立于清单执行，只比较字面标题。单行的简单 section 或 chapter 可定位，部分复杂命令和外部包含会标为未解析。宏、条件分支、逐字环境、注释转义、跨文件展开可能漏报或误报。未检查摘要、封面、附录语义、科学内容或格式合规。插件可定义不合理的目标，MATCH 仅表示与该目标一致。

## 验证

运行测试可检查作者改选、两个模板、同类扩展、清单拒绝、章节顺序、注释和部分逐字环境。解析器不会展开外部文件与宏。用标准模板跑通标题比对也不能证明参考文献齐备。例如论文骨架引用的 references.bib 需由作者提供。
