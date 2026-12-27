# 从 Git 升级已运行的赛马站点

适用于旧版项目安装脚本建立的 Ubuntu 单桌服务。升级依赖现有 horse-racing.service、venv、SQLite 和 /etc/nginx/conf.d/horse-racing.conf。只支持 127.0.0.1:8765，需使用已有的 Python 3.8 或更新版本。无需上传 dist 压缩包。

**旧版 Git 跟踪 data/racing.sqlite，新版已移除跟踪。不要在旧运行目录直接 git pull、checkout、reset 或 clean。** 脚本从独立目录复制运行文件，不改变服务目录的 Git 索引。后续也应从独立目录部署。

## 1. 在服务器的现有仓库拉取并导出

~~~bash
cd /home/ubuntu/Horse-racing
git fetch origin main &&
release=$(mktemp -d) &&
git archive --format=tar --output="$release/source.tar" FETCH_HEAD &&
tar -xf "$release/source.tar" -C "$release" &&
sudo python3 "$release/deploy/upgrade.py"
~~~

如果现有目录并非 Git 仓库，可在有仓库访问权限的账号下改用独立克隆。以下命令与上面二选一。

~~~bash
release=$(mktemp -d) &&
git clone --depth 1 --branch main https://github.com/shanglily01-lab/Horse-racing.git "$release" &&
sudo python3 "$release/deploy/upgrade.py"
~~~

预检显示实际服务目录、数据库路径和真人账户数。核对这些信息，并独立保存一份数据库备份。预检不替换线上文件。若预检报错，请先查清环境差异，不要改用全新安装脚本覆盖线上目录。

## 2. 在同一个终端升级

确认后台仅有一号桌且没有在途充值、提现或支付回调。旧版注单存在进程内存，脚本只能轮询一号桌完成结算，不能保证其他桌已完成。升级会临时让本站对外返回 HTTP 503，支付渠道也无法送达回调。多桌或存在待处理交易时不要执行。

~~~bash
sudo python3 "$release/deploy/upgrade.py" --apply
~~~

核对提示后输入 YES。不要在更新期间关闭终端。脚本等待旧版结算，停服后使用 SQLite backup 建立一致性快照并校验，备份涉及的代码、站点配置及已有 .env。默认备份位于 /var/backups/horse-racing/ 下的独立目录。只复制运行文件，不复制 data、.env、venv 或 .git。

新服务通过健康检查后，脚本逐条比较真人账号、余额和已有业务记录。原有金币流水的描述字段允许新版补全文字。检测到不一致或启动失败，会在开放流量前尝试还原快照与原代码。自动恢复失败则保持维护模式，检查 sudo journalctl -u horse-racing -n 80 及备份目录。开放后公网校验失败不会自动回退数据库，以免丢失新交易。升级后要求旧页面刷新并重新登录。

## 3. 升级后检查

~~~bash
curl -fsS http://127.0.0.1:8765/api/health
curl -fsS https://jphorseracing.xyz/ | grep menu-feedback
~~~

检查后台的真人数量、余额、交易流水、运行监控及意见箱。生产系统的 Nginx、DNS、支付回调和备份恢复仍需实际核实。本地测试模拟了 Linux 服务控制，没有在生产服务器执行。
