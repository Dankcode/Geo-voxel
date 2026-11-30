# 在任意地点生成房子：填入你自己的 OpenStreetMap 密钥

[English](GENERATE-A-PLACE.md) · [README](../README.zh-CN.md)

自带的示例和巴吞鲁日地图不需要任何设置。要生成**其他地方**的房子，生成器要通过 *Overpass 服务器*从
[OpenStreetMap](https://www.openstreetmap.org) 读取那里的建筑和街道。公共服务器大家共用、经常很忙，只适合少量使用，
所以新地点需要**你自己的密钥**。本指南用 [Overpass.ch](https://overpass.ch)：免费、不用绑信用卡，每月 10,000 次查询
（每个地点用一次），同一个密钥还能按名字搜索地点。密钥只存在你的浏览器（或终端）里，只会发给这个服务器。

## 1. 申请免费密钥

打开 **<https://overpass.ch/signup>**，用 Google 账号（1）或邮箱（2）注册。验证邮箱后打开 **API keys** 页面
（<https://overpass.ch/dashboard/keys>），新建一个密钥并复制。

![Overpass.ch：创建账号](img/guide/place-01-signup.jpg)

如果你把密钥限定在某些网站上使用，要加上 `https://dankcode.github.io`（在线查看器）和 `http://localhost:5180`（`npm run app`）。

## 2. 在查看器里保存密钥

打开 **Map generator**（1）。在顶部的 **OpenStreetMap key** 框里，服务器保持 **Overpass.ch**（2），粘贴密钥（3），
点 **Save and test**（4）。显示 **✓ The key works**（5）就好了；之后框的标题会显示 **key saved ✓**，可以收起来。

![密钥已粘贴、保存并测试通过](img/guide/place-02-key.jpg)

其他服务器：**Geofabrik**（付费）；**Another server** 用于任何把密钥放在网址里的 Overpass 服务器（填入网址，在放密钥的
位置写 `{key}`，例如 `https://overpass.nextgis.com/{key}/api/interpreter`，见[服务器列表](https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances)）；
**Public servers, no key** 只适合随便看看。某个服务器在你的网络里打不开时，换一个试试。

## 3. 选地点并生成

输入地址、地名或 `纬度, 经度`，点 **Go**（1），地图会通过你的密钥加载那里的数据。点地图选中心（2），再设置半径（3）
和风格（4）。

![波特兰 Sellwood：1.5 个街区内有 77 栋房子](img/guide/place-03-area.jpg)

点 **Request generation**（1），再点 **Start in this browser**（或改在本机运行）。进度框显示四个步骤（2），日志开头几行（3）
就是通过你的密钥读取地点数据。在浏览器里每栋约 10–30 分钟（离中心最近的 4 栋），本机安装后每栋约 4 分钟（最多 12 栋）。
完成后点 **Show it here**。

![运行中：已通过你的密钥读取地点](img/guide/place-04-running.jpg)

![波特兰 1225 Southeast Spokane Street：按它在 OpenStreetMap 上的轮廓生成](img/guide/place-05-result.jpg)

## 用命令行

```sh
export GEO_OSM_KEY=你的密钥                          # Windows PowerShell：$env:GEO_OSM_KEY="你的密钥"
cd architecture/pipeline
python run_request.py --lat 45.4652 --lon -122.6530 --blocks 1.5
```

设置了 `GEO_OSM_KEY` 时默认用 Overpass.ch；要用别的服务器，把 `GEO_OSM_SERVER`（或 `--osm-server`）设为它的网址，
放密钥的位置写 `{key}`。在 `npm run app` 下，查看器会自动把保存的密钥交给你电脑上的生成器。

## 出问题时

| 看到的提示 | 怎么办 |
|---|---|
| **Add your OpenStreetMap key first** | 地点不在自带地图范围内，而且还没保存密钥：做第 2 步，再点一次 Request generation。 |
| **✗ The server refused the key (HTTP 401)** | 密钥不对或不完整：点 **Show**，和账号里的密钥对一下。 |
| **✗ … (HTTP 403)** | 密钥被限定在别的网站上：把这个查看器的网址加进去。 |
| **… reached the server's rate limit** | 免费套餐每分钟最多 30 次查询，等一分钟。 |
| **✗ No answer from the server** | 没联网、服务器宕机，或者自定义网址写错了。 |
| 终端里出现 `OpenStreetMap server refused the key` | 用 `echo $GEO_OSM_KEY` 检查密钥。 |

建筑、街道和地址数据 © OpenStreetMap contributors，遵循[开放数据库许可（ODbL）](https://www.openstreetmap.org/copyright)；
发布用这些数据生成的房子时，请保留这条署名。
