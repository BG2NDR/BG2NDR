# Setup / 部署说明

1. 在 GitHub 新建与账号用户名完全相同的 public 仓库，勾选 Add README。若已有该仓库，请不要覆盖原有内容，先备份并合并。
2. 将本包解压，把 README.md、profile.json、generate.py、raven.txt、dark_mode.svg、light_mode.svg 和隐藏目录 .github 上传至仓库根目录；不要把 ZIP 文件直接上传。SETUP.md 可不上传。
3. 修改 profile.json：display_name 是卡片显示的昵称，fields 是公开资料，quote 是底部签名。默认 meow 只是示例昵称。raven.txt 是纯 ASCII 渡鸦图案，两个主题共用。删除任何你不想公开的字段。
4. 在 Actions → Update profile card → Run workflow → Run workflow 手动运行，默认分支上才会运行。如果首次提交已包含工作流，也可能自动运行。Actions 禁用时需要先启用。若写入被仓库策略或分支保护拒绝，请先查看日志，不要盲目放宽安全策略。
5. 默认每日 UTC 04:17 运行一次（北京时间 12:17），可能延迟。资料或生成器变更也会触发。仅当 SVG 内容发生变化才提交。公开仓库长时间无活动可能被 GitHub 禁用定时任务，重新启用即可。

## Local preview / 本地预览

在该目录执行 `python3 generate.py --preview`，只使用标准库，不联网，覆盖当前目录的两个 SVG（先备份自定义 SVG）。

`python3 generate.py --username YOUR_GITHUB_NAME` 使用公开 API 刷新真实数据；不读取私人 Token 或私有仓库。网络/API 错误会中止生成，保留原卡片。共享 IP 的 API 限流可能导致任务偶尔失败。

## Stats / 统计口径

- Public repos：该账号拥有的公开仓库（包括 fork 和主页仓库，不含组织拥有的仓库）。
- Stars received：上述仓库获得的 stars 总和，不是你给其他项目点的 stars。
- Indexed commits：GitHub 公开提交搜索中归属于该账号的提交数量，仅是搜索索引口径（主要默认分支），不等于全历史提交数或贡献图；不完整搜索显示 N/A。
- Followers：公开的关注者数量。
- 代码行数未加入：仓库代码量、个人贡献行数、增删行的含义不同；不为展示统计而扫描所有仓库。

## Security / 安全

只访问 api.github.com 的公开数据；不需要 PAT、不用 pip 或第三方统计站。唯一外部 Action 是 GitHub 官方 actions/checkout，固定到完整提交 SHA。工作流使用自动签发且局限于当前仓库的 GITHUB_TOKEN，仅显式授权 contents: write 以便提交 SVG；这仍然是当前仓库的写权限。只在默认分支运行，不接受 PR 触发。注意 README 仓库、历史及配置内容均公开。不要放真实姓名、学校、私人邮箱、主机名、密钥或其他不愿公开的资料。若想完全避免自动写权限，删除 .github/workflows/update.yml，手动生成 SVG 即可。

## Arch Linux 终端上传（新建仓库）

先在 GitHub 创建与你账号同名的 Public 仓库，勾选 Add README。将压缩包下载到 ~/Downloads（如果实际下载目录不同请替换路径）。以下 USERNAME 都替换成自己的 GitHub 用户名。

```sh
cd ~/Downloads
git clone https://github.com/USERNAME/USERNAME.git
cd USERNAME
git status
unzip -o ../raven-github-profile.zip -d .
git status
git add -- README.md profile.json generate.py raven.txt dark_mode.svg light_mode.svg SETUP.md .github/workflows/update.yml
git diff --cached --stat
git commit -m "Add raven terminal profile"
git push
```

`unzip -o` 会覆盖同名文件，仅适用于上述新建仓库；旧仓库先备份，审查合并，不要直接覆盖。`git add` 仅暂存指定文件（包含隐藏工作流）；`--` 结束参数解析。`git diff --cached --stat` 查看待提交文件；`git commit` 本地记录变更，`git push` 将提交发布到公开 GitHub 仓库。不要提交 ZIP 或其他私密文件。HTTPS 使用已配置的凭据；如果 GitHub 拒绝密码认证，使用已有 SSH 配置或 GitHub 支持的认证方式，不要把令牌放进命令或仓库。无需 sudo 或强制推送。

如果系统没有 unzip，可用 `python3 -m zipfile -e ../raven-github-profile.zip .` 解压（同样可能覆盖现有文件）。
