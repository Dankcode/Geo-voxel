# 在任意地点生成房子：填入你自己的 OpenStreetMap 密钥

[English](GENERATE-A-PLACE.md) · [README](../README.zh-CN.md)

自带的示例和 Baton Rouge 地图不需要任何设置就能用。要生成**其他任何地方**的房子，生成器要通过一个 *Overpass 服务器*
从 [OpenStreetMap](https://www.openstreetmap.org) 读取那里的建筑和街道。公共 Overpass 服务器免费，但大家共用，经常很忙，
只适合少量使用。所以为新地点按 **Request generation（请求生成）** 时，会要求填入**你自己的密钥**，用托管的 Overpass 服务器。

下面以 [Overpass.ch](https://overpass.ch) 为例：免费套餐不用绑信用卡，每月 10,000 次查询（生成一个新地点用一次），
同一个密钥还能用来按名字搜索地点。其他需要密钥的 Overpass 服务器也可以用（见第 2 步）。

| 项目 | 位置 |
|---|---|
| 密钥 | 你的 Overpass.ch 账号 → API keys |
| 填在哪里 | **Map generator → OpenStreetMap key**（浏览器），或 `GEO_OSM_KEY`（命令行） |
| 用来做什么 | 读取你选的地点周围的建筑和街道，以及按名字查找地点 |
| 保存在哪里 | 只存在你的浏览器里（或你的终端里），只会发给你选的那个服务器 |

## 1. 申请免费密钥

1. 打开 **<https://overpass.ch/signup>**，用 Google 账号注册（1），或者用邮箱和密码注册（2），然后验证邮箱。
2. 在账号里打开 **API keys** 页面（<https://overpass.ch/dashboard/keys>），新建一个密钥，复制下来。

![Overpass.ch：创建账号](img/guide/place-01-signup.jpg)

> **把密钥限定在查看器的网址上**（可选，更安全）。Overpass.ch 可以把密钥限定在某些网站上使用。如果你这样设置，
> 要把打开查看器的每个网址都加进去：在线查看器是 `https://dankcode.github.io`，`npm run app` 是 `http://localhost:5180`。
> 从其他网址使用这个密钥会被拒绝（HTTP 403）。

## 2. 在 Map generator 里填入密钥

1. 打开查看器，切到 **Map generator** 标签（1）。
2. 还没保存密钥时，面板顶部的 **OpenStreetMap key** 框是展开的。服务器保持 **Overpass.ch**（2），也可以选别的（见下表）。
3. 把密钥粘贴到 **API key**（3）。按 **Show** 可以显示出来，核对一下是否完整。
4. 按 **Save and test（保存并测试）**（4）。**Get a free key ↗**（5）会打开注册页面。

![Map generator 里的 OpenStreetMap key 框](img/guide/place-02-key.jpg)

测试只发一个很小的查询。显示 **✓ The key works** 时，框的标题会变成 **key saved ✓**（1、2），之后可以把框收起来，
密钥会一直保存在这个浏览器里。

![密钥已保存并且可用](img/guide/place-03-saved.jpg)

**其他服务器。** 在 **Server** 里：

| 选项 | 什么时候用 |
|---|---|
| **Overpass.ch** | 默认：有免费套餐，密钥还能按名字搜索地点 |
| **Geofabrik** | 你有付费的 Geofabrik Overpass 账号时 |
| **Another server（其他服务器）** | 任何把密钥放在网址里的 Overpass 服务器。填入网址，在放密钥的位置写 `{key}`，例如 `https://overpass.nextgis.com/{key}/api/interpreter`。各服务器的网址见 [Overpass 服务器列表](https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances) |
| **Public servers, no key（公共服务器，无密钥）** | 只适合随便看看。公共服务器有响应时也能生成，但经常很忙 |

如果某个服务器在你的网络里打不开，换一个服务器试试。

## 3. 选地点并生成

1. 输入地址、地名或 `纬度, 经度`，按 **Go**（1）。填了 Overpass.ch 密钥时，地点搜索也用它；否则用 OpenStreetMap 自己的搜索。
2. 地图会从你的服务器加载那里的建筑。点地图（2）把区域中心放在那里，区域内的房子会变红。
3. 设置半径（3）：1 到 2 个街区（一个街区约 110 米）。
4. 给整个区域选一种风格（4），或者在列表里给每栋房子单独选。

![俄勒冈州波特兰 Sellwood：1.5 个街区内有 77 栋房子](img/guide/place-04-area.jpg)

5. 按 **Request generation**（1）。在浏览器里会先问一下（首次下载约 40 MB，见 [README](../README.zh-CN.md)）；
   按 **Start in this browser（在这个浏览器里开始）**（2），或者 **Run it on my computer instead（改在我的电脑上运行）**。

![先按 Request generation，再按 Start in this browser](img/guide/place-05-request.jpg)

6. 进度框会显示四个步骤（1）。日志开头几行（2）就是用你的密钥读取地点数据，这里是 *2986 buildings, 221 streets*。
   接着逐栋规划、检查、建模：在浏览器里每栋约 10–30 分钟（只做离中心最近的 4 栋），本地安装后每栋约 4 分钟（最多 12 栋）。
   保持标签页打开，完成后按 **Show it here（在这里显示）**。

![运行中：已通过你的密钥读取地点，正在规划](img/guide/place-06-running.jpg)

新房子会出现在 **Buildings list（建筑列表）** 里新区域的下面，也会出现在 **Map generator → Generated areas** 里。

![波特兰 1225 Southeast Spokane Street：按它在 OpenStreetMap 上的轮廓生成](img/guide/place-09-result.jpg)

密钥不会写进日志、房子的文件或地址栏。

## 用命令行

先在终端里设置一次密钥，再运行请求（先激活 `.venv`）：

```sh
export GEO_OSM_KEY=你的密钥                          # Windows PowerShell：$env:GEO_OSM_KEY="你的密钥"
cd architecture/pipeline
python run_request.py --lat 45.4652 --lon -122.6530 --blocks 1.5
```

设置了 `GEO_OSM_KEY` 时，生成器默认用 Overpass.ch。要用别的服务器，设置 `GEO_OSM_SERVER`（或者传 `--osm-server`），
值是那个服务器的网址，放密钥的位置写 `{key}`：

```sh
export GEO_OSM_SERVER='https://overpass.geofabrik.de/{key}/api/interpreter'
```

`--osm-key` 也能传密钥，但会留在 shell 历史记录里，用环境变量更安全。没有密钥时，会依次尝试公共服务器。

在 `npm run app` 下运行查看器时，**Request generation** 会把浏览器里保存的密钥交给你电脑上的生成器。
如果查看器只显示一条要复制的命令，它会在命令里加上 `--osm-server`，并提示你先设置 `GEO_OSM_KEY`。

## 出问题时

| 看到的提示 | 怎么办 |
|---|---|
| 按 Request generation 后出现 **Add your OpenStreetMap key first** | 这个地点不在自带地图范围内，而且还没保存密钥。在自动展开的框里粘贴密钥（1），按 **Save and test**，再按一次 Request generation（2）。 |
| **✗ The server refused the key (HTTP 401)** | 密钥不对或不完整：按 **Show**，和账号里的密钥对一下，或者新建一个密钥。 |
| **✗ … (HTTP 403)** | 密钥被限定在别的网站上：把这个查看器的网址加到密钥里（第 1 步）。 |
| **The key works, but you have reached the server's rate limit** | 免费套餐每分钟最多 30 次查询，等一分钟。 |
| **✗ No answer from the server** | 没联网、服务器宕机，或者自定义网址写错了。检查网址后再试。 |
| 终端里出现 `OpenStreetMap server refused the key` | 同上，是 `GEO_OSM_KEY` 的问题：用 `echo $GEO_OSM_KEY` 检查。 |
| `… needs your API key: set GEO_OSM_KEY` | `GEO_OSM_SERVER` 里有 `{key}`，但这个终端里没设置密钥。 |
| 新地点的地图一直是空的 | 服务器没响应，或者 OpenStreetMap 上这里没有画建筑。地图下方的提示会说明是哪种情况。 |

![没有密钥时按 Request generation：密钥框会展开并提示填写](img/guide/place-07-needed.jpg)

![密钥被拒绝：框的标题显示 key refused](img/guide/place-08-refused.jpg)

## 关于数据

建筑、街道和地址来自 OpenStreetMap，© OpenStreetMap contributors，遵循
[开放数据库许可（ODbL）](https://www.openstreetmap.org/copyright)。发布用这些数据生成的房子时，请保留这条署名。
本指南里的地点是俄勒冈州波特兰的 Sellwood。
