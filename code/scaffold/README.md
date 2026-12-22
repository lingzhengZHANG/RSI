# 进化 Agent 骨架（本机可跑）

只用 Python 标准库，Python 3.9+ 直接运行。

## 跑通示例

```bash
cd project4test/code/scaffold
python3 -m evolution.cli demo
```

会依次执行：

1. 从 `sample_data/reports/` 提取候选经验卡
2. 按失败签名聚类、找反例、判定升格
3. 写入 `data/experiences/{skill,domain,global}/`
4. 检索示例 query 的 Top-k 经验
5. 打印周报摘要

## 常用命令

```bash
# 用配置文件运行
python3 -m evolution.cli extract  --config config.example.json
python3 -m evolution.cli cluster  --config config.example.json
python3 -m evolution.cli retrieve --config config.example.json --domain music --skill playlist_edit --query "歌单续写 30 分钟 轻快"
python3 -m evolution.cli report   --config config.example.json
```

## 换成真实脱敏数据

复制 `config.example.json` 为 `config.local.json`（不要提交），把路径改成脱敏数据位置即可。

## 边界

- 本骨架只做：提取 → 聚类 → 入库 → 检索 → 周报。
- 不改任何线上文件，不调用生产接口。
- 经验卡是脱敏结构，不要写入真实用户原文。
