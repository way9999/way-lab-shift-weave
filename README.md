# shift-weave

在资格、休息间隔和个人班次上限内安排值班。

状态为可本地运行的实验。需要 Python 3.10 或更高版本，仅用标准库。示例使用合成数据。

```sh
python -B project.py example.json
python -B selfcheck.py
```

rest 是非负整数时长。workers 每项含唯一 id 和非负整数 limit。shifts 每项含唯一 id、非负整数 start、较大的整数 end，以及合格人员到非负整数成本的 costs 映射。所有时间使用相同单位。输出 assignments 覆盖每个班次，null 表示缺岗。目标为 [缺岗数, 总成本]。

命令读取一份 UTF-8 JSON。baseline 和 candidate 返回两套方案。objective 按顺序最小化，第一项相同时再比较第二项。无效输入退出码为 2。

基线按开始时间和班次名排序，选择成本最低的可用人员，平局按人员名。精确搜索缓存各人的下次可用时间和剩余班数。仅适合短排班，状态数可能指数增长，有 Python 递归深度限制。实际排班仍须核对适用规则。

自检逐项核对基线决策和候选方案，在小规模输入上穷举最优目标。相同目标允许不同方案。许可证见 LICENSE。
