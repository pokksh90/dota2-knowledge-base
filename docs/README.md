# 刀塔2大师知识库 · 静态站

单文件页面：`index.html`。数据由仓库根目录的 `index.json` 与 `data/*.json` 只读生成，不单独维护副本。

## 重建

在仓库根目录执行：

```bash
python3 docs/build.py
```

`build.py` 默认读取仓库根目录的 `data/`；如果在其他位置构建，可用环境变量指定：

```bash
DOTA2_KB_DIR=/path/to/dota2-knowledge-base python3 docs/build.py
```

## GitHub Pages

仓库设置 → Pages → Source 选择 `Deploy from a branch`，分支 `main`、目录 `/docs`，保存后即可通过 GitHub Pages 访问本页。
