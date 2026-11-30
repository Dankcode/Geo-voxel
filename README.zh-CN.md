# Map Interior Generator（地图室内生成器）

[English](README.md) · **简体中文**

**真实地图数据 → 可以走进去的建筑。** 在地图上选一个地方，生成器就会根据 OpenStreetMap 上每栋房子的轮廓，
规划出房间、平面图、门窗、楼梯、屋顶和家具，并按建筑规范逐项检查。每栋建筑都会得到一个 3D 模型（IFC4）、
一套平面图，以及一个给游戏引擎用的 JSON 文件。

*原名 Geo-voxel。平面布局沿用 Merrell、Schkufza 和 Koltun 的论文《Computer-Generated Residential Building
Layouts》（SIGGRAPH Asia 2010）。整个过程不调用 AI 模型：同样的输入永远得到同样的建筑。*

> 界面目前是英文的。本文把每个按钮的英文原名用 **粗体** 标出，后面附上中文说明，方便对照截图操作。

![查看器：一栋生成的两层住宅、它的房间和设计检查](docs/img/guide/tour-01-overview.jpg)

## 目录

- [在浏览器里使用](#在浏览器里使用) —— 不用安装，也能生成
- [安装](#安装) —— 在本机生成更快
- [使用方法](#使用方法) —— 截图教程
- [在任意地点生成](docs/GENERATE-A-PLACE.zh-CN.md) —— 申请免费的 OpenStreetMap 密钥，一步步来
- [修改房屋数据](#修改房屋数据) —— 自定义风格和房间面积
- [导出](#导出) · [命令行](#命令行) · [常见问题](#常见问题)

## 在浏览器里使用

用电脑上的 Chrome、Edge、Firefox 或 Safari 打开 **<https://dankcode.github.io/Geo-voxel/houses/>**（手机可以浏览，
生成建议用电脑）。所有功能都能用，包括 **Request generation**、**Regenerate** 和 **Edit house data**：生成器就在
网页里运行。

**只需下载一次。** 第一次生成时，页面会先询问，确认后下载生成器：

| 内容 | 大小 | 用途 |
|---|---|---|
| 网页版 Python（[Pyodide](https://pyodide.org)）以及 numpy、scipy、shapely | 约 37 MB | 生成器是用 Python 写的 |
| 生成器本身（Python）和实体建模器（WebAssembly） | 约 3 MB | 规划、建模、屋顶 |

浏览器会缓存这些文件，之后几秒钟就能启动。不需要安装任何东西，房子是在你自己的电脑上、
在这个标签页里规划出来的；唯一发出去的，是生成新地点时向你的 OpenStreetMap 服务器发的地图查询。

（这些文件和网站在同一个地址，不经过 jsDelivr 等第三方 CDN。国内访问 GitHub Pages 较慢时，第一次下载可能要
几分钟；也可以按下面的步骤在本机安装。）

![是否在浏览器里生成？第一次会显示要下载多少](docs/img/guide/browser-01-ask.jpg)

**需要多长时间**（笔记本电脑上实测；运行期间请不要关闭标签页）：

| 操作 | 在浏览器里 | [本机安装](#安装)后 |
|---|---|---|
| 给房子换风格，或应用 **Edit house data** | 约 2 分钟 | 约 1 分钟 |
| 重新生成一栋房子（重新排房间） | 每个方案约 10 分钟，最多试 3 个方案 | 每个方案约 4 分钟 |
| 生成新区域 | 离中心最近的 4 栋，逐栋生成 | 最多 12 栋 |

进度框会显示每一步：**1 Python → 2 numpy、scipy → 3 工具 → 4 生成**，下面是运行日志。

![在浏览器里运行：四个步骤和日志](docs/img/guide/browser-02-running.jpg)

**结果保存在哪里。** 在浏览器里生成的建筑保存在**这个浏览器**里（网站存储），和其他建筑一起出现在列表中，
并在 **Map generator → Made in this browser** 里列出。要保存文件，打开这栋建筑，用 **Save / export** 栏下载：
**IFC model (.ifc)**、游戏导出、平面数据或网格。点 **Remove them from this browser** 可以删除它们；在浏览器设置里
清除该网站的数据也会删除。

![在浏览器里生成的房子，带 IFC 下载按钮](docs/img/guide/browser-03-done.jpg)

![Map generator → Made in this browser](docs/img/guide/browser-04-local.jpg)

浏览器里跑的是和本机同一份 Python 代码和检查，生成的房子也一样。

**要生成自带地图以外的地点**，需要你自己的 OpenStreetMap 密钥（在 Overpass.ch 免费申请，一分钟左右）：
每一步见 **[docs/GENERATE-A-PLACE.zh-CN.md](docs/GENERATE-A-PLACE.zh-CN.md)**。

## 安装

可选：浏览器已经能完成所有操作。安装后生成速度约快一倍，生成区域最多 12 栋，也方便修改代码。需要 **Python 3.10 以上**和 **Node.js 20 以上**，
其他依赖都通过 pip 和 npm 安装，不用编译任何东西。

```sh
git clone https://github.com/Dankcode/Geo-voxel && cd Geo-voxel

python3 -m venv .venv && source .venv/bin/activate      # Windows 请用 WSL
pip install -r architecture/requirements.txt
# 国内可加镜像：pip install -r architecture/requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

npm install                                             # 国内可加 --registry=https://registry.npmmirror.com
npm run app                                             # 打开 http://localhost:5180/houses/
```

`npm run app` 会自动找到 `.venv/` 里的 Python（也可以用环境变量 `GEO_VOXEL_PYTHON=/path/to/python` 指定）。
运行期间请不要关掉这个终端：查看器里的 **Request generation**、**Regenerate**、**Edit house data** 这几个按钮都是
通过它在本机调用生成器的。

**不需要 FreeCAD 或 Blender**。模型由 [manifold3d](https://github.com/elalish/manifold) 构建并写成 IFC4 文件，
FreeCAD、Blender（Bonsai 插件）和各种 BIM 软件都能打开。

## 使用方法

上面截图里的编号：

| # | 按钮 | 作用 |
|---|---|---|
| 1 | **☰ Buildings list** | 建筑列表，按区域分组 |
| 2 | **Buildings / Map generator** | 在 3D 查看器和地图生成页之间切换 |
| 3 | **Exterior / Level 1 / Level 2** | 外观 / 在第 1 层、第 2 层剖开 |
| 4 | **Furniture / Shell only** | 显示家具 / 只看墙体 |
| 5 | **Regenerate…** | 重新生成这栋房子：层数、每层房间数、车库、风格 |
| 6 | **Edit house data** | 修改生成器用到的风格和房间面积（见[下文](#修改房屋数据)） |
| 7 | **3D model / Blueprint** | 3D 模型 / 各层平面图 |
| 8 | 右侧面板 | 地图上关于这栋楼的信息、设计检查结果、每个房间的面积 |
| 9 | **Save / export** | 下载这栋建筑的文件（见[导出](#导出)） |

鼠标左键拖动旋转，右键拖动平移，滚轮缩放。

### 1. 选一栋建筑

点 **☰ Buildings list**（1），再点一栋建筑。列表里有三栋示例住宅（每栋有五六种风格）、巴吞鲁日的两条生成街道，
以及中国高层住宅楼。

![建筑列表](docs/img/guide/tour-02-list.jpg)

### 2. 看内部

**Level 1 / Level 2**（1）在对应楼层把房子剖开；**Shell only** 隐藏家具。**Blueprint** 画出每一层的平面图，
鼠标指到房间上会显示名称和面积。

![在第 1 层剖开，带家具](docs/img/guide/tour-03-level1.jpg)

![两层的平面图](docs/img/guide/tour-04-blueprint.jpg)

### 3. 生成一个新区域

0. 要生成自带巴吞鲁日地图以外的地点，先在面板顶部的 **OpenStreetMap key** 框里保存一次你的 OpenStreetMap 密钥：
   怎么免费申请见[在任意地点生成房子](docs/GENERATE-A-PLACE.zh-CN.md)。
1. 切到 **Map generator** 页。在（1）输入地址、地名或 `纬度, 经度`，点 **Go**。
2. 在地图上点一下（2），以那里为中心。范围内的房子会变成红色。
3. 拖动（3）设置半径：1 到 2 个街区（一个街区约 110 米）。
4. 在（4）给整个区域选一种风格，或者保持 **Inferred per house**（按每栋房子自动推断），也可以在列表里给每栋单独选。
5. 点 **Request generation**（5）。在浏览器里会先询问（见[在浏览器里使用](#在浏览器里使用)），然后出现进度框（浏览器里
   每栋约 10 分钟，本机安装后约 4 分钟），完成后点 **Show it here** 查看。

![地图生成页：在巴吞鲁日选了 1.5 个街区](docs/img/guide/tour-05-map.jpg)

![在 Map generator 里保存好的 OpenStreetMap 密钥](docs/img/guide/place-03-saved.jpg)

每栋房子的类型和风格（ranch 牧场式平房、bungalow 平房、cottage 小屋、shotgun 狭长"猎枪屋"、两层住宅）由地图数据决定，房间按它自己的轮廓来排。

![在 Park Boulevard 和 South 17th Street 生成的六栋房子](docs/img/generated-streets.jpg)

### 4. 重新生成一栋房子

选中一栋房子，点 **Regenerate…**：

- **Storeys**（1，层数）和 **Style**（2，风格）作用于整栋房子；
- （3）设置**每一层**的卧室、卫生间、书房、厕所数量；
- **Regenerate**（4）按这些数字，从地图轮廓重新规划整栋房子；
- **Restyle only**（5）保留房间布局，只换外观：墙面、屋顶、窗、门廊和装饰线。

原来的版本会保留在列表里，新版本加在它旁边。

![Regenerate 面板](docs/img/guide/tour-06-regenerate.jpg)

示例住宅在列表里都有五六种风格，用的是同一张平面图：

![2116 Quail Oak Drive：同一平面，六种风格](docs/img/same-plan-styles.jpg)

### 5. 高层住宅

列表里还有 10–34 层的中国住宅板楼，每层 2、4 或 6 户。用楼层选择器（1）或键盘 **[** 和 **]** 逐层查看。
**Regenerate…** 可以设置层数、每层户数、户型面积、卧室数和五种立面之一。

![24 层板楼的第 4 层剖切](docs/img/guide/tour-07-highrise.jpg)

![24 层板楼：同一平面，五种立面](docs/img/viewer-highrise-styles.jpg)

## 修改房屋数据

每栋房子的外观和布局都来自一组数字：墙面、装饰线和屋顶的颜色，屋顶形式和坡度，层高，窗的尺寸，材料，
以及每种房间的目标面积。**Edit house data**（编辑房屋数据）让你不用改代码就能修改它们，旁边有实时草图，
改好后可以直接应用到当前选中的房子：

![Edit house data：以 Craftsman 为基础做一个新风格，带草图](docs/img/guide/data-03-style.jpg)

![同一平面：内置的 Craftsman 与自定义的 "My craftsman"](docs/img/guide/data-07-before-after.jpg)

你的修改保存在一个小文件 `architecture/data/house-data.json` 里，也可以直接手动编辑。
**详细步骤：[docs/EDIT-HOUSE-DATA.zh-CN.md](docs/EDIT-HOUSE-DATA.zh-CN.md)**（[English](docs/EDIT-HOUSE-DATA.md)）。

## 导出

模型下方的 **Save / export** 栏可以下载：

| 按钮 | 内容 |
|---|---|
| Game export | `building-export@1` JSON：房间、门（连接哪两个房间、朝向）、窗、楼梯、家具、车库 |
| Blueprint data | 每层的房间、墙、门、窗和家具轮廓，单位米 |
| 3D model mesh | 查看器显示用的三角网格 |

每栋建筑的 IFC4 模型在生成时写到你电脑上：住宅在 `architecture/areas/<区域>/deliver/bim/<key>.ifc`，
高层在 `architecture/highrise/buildings/<id>/<id>.ifc`。可以用 FreeCAD（BIM 工作台）、Blender（Bonsai 插件）
或其他 BIM 软件打开，也可以用 `IfcConvert house.ifc house.glb` 转成 glTF。在游戏引擎里怎么用见
[docs/INTEGRATE.md](docs/INTEGRATE.md)（英文）。

## 命令行

查看器的按钮就是在调用这些命令，你也可以自己运行（先激活 `.venv`）：

```sh
export GEO_OSM_KEY=你的密钥                                               # 自带地图以外的地点：见 docs/GENERATE-A-PLACE.zh-CN.md
cd architecture/pipeline
python run_request.py --lat 30.4380 --lon -91.1700 --blocks 1.5          # 生成某点周围的房子
python run_request.py --restyle examples quailoak-s1 prairie              # 同一平面，换风格
python run_request.py --regenerate examples stanford-s3 --rooms '{"1": {"bedroom": 4}}'   # 新平面，新的房间数
python run_request.py --highrise hr24-140 --dwellings 4 --style art_deco  # 生成一栋高层
python housedata.py --check                                               # 查看你的房屋数据改了什么
```

AI 编程助手（Claude Code、Codex、Cursor 等）也可以替你执行这些命令，例如：*"生成 30.438, −91.170 周围 1.5 个街区
的房子，并把第一栋改成 prairie 风格。"*

## 仓库结构

| 路径 | 内容 |
|---|---|
| `architecture/pipeline/` | 住宅生成器（Python）：布局规划、检查、3D 模型（`kernel.py`）、IFC（`ifcwrite.py`）、导出 |
| `architecture/highrise/` | 中国高层住宅生成器 |
| `architecture/data/` | 自带的地图数据，以及你的 `house-data.json` |
| `architecture/areas/` | 已生成的区域：平面、IFC 模型、图纸、导出文件 |
| `architecture/viewer/` | 查看器源码；`architecture/build_viewer.py` 把它打包到 `app/public/houses/` |
| `app/` | `npm run app`：提供查看器页面，并替按钮在本机运行生成器（`run-bridge.js`） |
| `docs/` | 研究发现、集成说明、本教程的截图 |

原来放在这里的体素地图生成器（Place Builder、`engine/`、`src/`）已于 2026-11-27 移出，由 voxel-tactics 负责把本项目
的导出文件转成体素地图。最后一个包含它的版本是提交 `a36cd10`。

生成的室内是合理且符合规范检查的设计，**不是**真实建筑的实测室内。展示时请注明这一点。

## 常见问题

| 问题 | 解决办法 |
|---|---|
| 按钮显示一条命令，而不是直接运行 | 这个查看器副本没有打包浏览器生成器（没有运行 `npm run app:build`）。在仓库目录里运行那条命令，或者改用 `npm run app`。 |
| 浏览器第一次运行停在第 1 或第 2 步 | 下载被拦截或中断（防火墙、网络断开）。刷新后重试；网速慢时 40 MB 可能要几分钟。 |
| 提示 **Add your OpenStreetMap key first**，或者密钥被拒绝 | 申请免费密钥并保存在 **Map generator → OpenStreetMap key** 里：见 [docs/GENERATE-A-PLACE.zh-CN.md](docs/GENERATE-A-PLACE.zh-CN.md#出问题时)。 |
| 浏览器里运行很慢 | 规划房间本来就慢（每个方案约 10 分钟）。请把标签页放在前台，有些浏览器会降低后台标签页的速度。想更快就在本机安装。 |
| 提示 `the Python package … is missing` | `npm run app` 用错了 Python：先激活 `.venv`，或设置 `GEO_VOXEL_PYTHON`。 |
| 生成要很久 | 每栋房子的规划和检查要几分钟，进度框里能看到日志。同一时间只运行一个请求。 |
| 改了风格却没变化 | 修改只对保存之后生成、换风格或重新生成的房子生效；点 **Save and restyle this house**。 |

## 数据与许可

代码：MIT（[LICENSE](LICENSE)）。地图数据 © OpenStreetMap 贡献者（ODbL），详见 [DATA.md](DATA.md)。
Pyodide（MPL-2.0）和 manifold3d（Apache-2.0）另行下载。
