# Fira WenKai Mono

将 Fira Code 的西文、编程连字与霞鹜文楷等宽的中文合并为一套中西文编程字体。

## 获取源码

`source/*.ttf` 使用 Git LFS 管理。首次克隆前请安装 Git LFS；已经克隆仓库时可执行：

```bash
git lfs install
git lfs pull
```

生成的 `dist/` 不提交到 Git，由本地构建或 GitHub Actions 产生。

## 构建

需要：

- [uv](https://docs.astral.sh/uv/)
- FontForge（命令行中可调用 `fontforge`）

```bash
uv sync
uv run python scripts/build_fonts.py
```

如 FontForge 不在 `PATH` 中：

```bash
uv run python scripts/build_fonts.py --fontforge /path/to/fontforge
```

成品输出到 `dist/`：Light 300、Regular 400、Medium 500，以及包含三款字体的
`FiraWenKaiMono.zip`。合并时以 Fira Code
为主，重叠码位保留 Fira Code 字形；中文轮廓等比放大至 1.20 倍，同时字符单元仍保持
西文的两倍宽。构建结束后会自动检查字体命名、字重、常用中西文字符、轮廓缩放、
2:1 宽度和 Fira Code 的 GSUB 连字表。

## 演示网页

演示站点源码位于 `pages/`。先完成字体构建并组装 Pages 目录：

```bash
uv run python scripts/prepare_pages.py
uv run python -m http.server 8000 --directory _site
```

打开 <http://localhost:8000/>。生成的 `_site/` 与 GitHub Pages 最终发布的目录结构一致：
演示首页位于根路径，字体与下载包位于 `_site/fonts/`。

## GitHub Actions 与 Pages

`.github/workflows/build-and-pages.yml` 会在推送到 `main`、Pull Request 或手动触发时
通过 Git LFS 拉取源字体并执行构建。ZIP 会作为 `FiraWenKaiMono-fonts` 工作流产物
保留 30 天；推送到 `main`
或手动运行时，还会把演示页、三款 TTF 和 ZIP 部署到 GitHub Pages。

首次使用前，在仓库的 **Settings → Pages → Build and deployment → Source** 中选择
**GitHub Actions**。Pull Request 只执行构建验证，不部署 Pages。

## 字形来源与许可

- 西文与编程连字：[Fira Code](https://github.com/tonsky/FiraCode)
- 中文及其他补充字符：[LXGW WenKai / 霞鹜文楷](https://github.com/lxgw/LxgwWenKai)，其字形亦源自 Klee 项目

两套源字体均以 [SIL Open Font License 1.1](https://openfontlicense.org/) 发布；
合并字体的名称表中保留了版权归属和许可证信息。
