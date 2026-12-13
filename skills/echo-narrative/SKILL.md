---
name: echo-narrative
description: 使用 ECHO 编排乡愁短片及赠予情感
version: "1.0"
---
# echo-narrative

## 使用场景与输入
使用 ECHO 编排乡愁短片及赠予情感。输入为用户创作需求、时长及已知设定。

## 方法与流程
Extract 原始记忆；Contextualize 地域语境；Humanize 具体感官细节；Offer 回应收件人，留言由后期或页面呈现。

## 输出和质量标准
输出 Film IR 对应字段，具体、可验证、不得修改用户锁定内容；缺失信息标记不确定。

## 异常处理
若约束冲突，优先用户事实和时间轴合法性；不得伪造事实。

## 示例
正例：根据用户明确给出的主体与场景选择一个可见动作。反例：使用空泛的 cinematic 代替具体镜头设计。

## 资源
参见 cineagent/contracts.py 的 FilmIR。
