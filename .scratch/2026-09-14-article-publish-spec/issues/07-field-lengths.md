# 标题、正文与评论的长度

Type: grilling
Labels: wayfinder:grilling
Status: resolved

Blocked by:

## Question

文章标题、文章正文、评论正文的长度上限是多少？是否允许空标题或空正文？

已锁定的邻近约定：制作稿 `PATCH` 改标题/正文；评论只有创建没有 PATCH；API 风格与账号 REST 一致。webook 标题 `varchar(4096)`、正文 BLOB。本仓库账号用户名 3–50、邮箱最大 255。

不要重开路径或状态机。只定校验边界，以便写进规格。

## Answer

标题、正文、评论去掉首尾空白后都不能空，最短 1 个字符。上限按 Unicode 码点：标题 128，正文 65535，评论 1024。超限或为空 → 422。保存未发布制作稿与发布使用同一套长度规则。
