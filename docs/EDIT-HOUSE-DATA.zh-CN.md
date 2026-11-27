# 修改房屋数据：自定义风格和房间面积

[English](EDIT-HOUSE-DATA.md) · **简体中文**

生成器给每栋房子定外观、排布局，靠的是一组数字：颜色、屋顶形式和坡度、层高、窗、材料，以及每种房间的目标面积。
本教程一步步说明怎样在查看器里修改这些数字、保存，并应用到某栋房子上。

> 界面是英文的，按钮名用 **粗体** 原样写出，方便和截图对照。

在发布版查看器（<https://dankcode.github.io/Geo-voxel/houses/>）里就能用，不需要安装：生成器在网页里运行，第一次
运行时下载一次（约 41 MB，见 [README → 在浏览器里使用](../README.zh-CN.md#在浏览器里使用)）。在本机用 `npm run app`
打开也一样，只是更快。两者的区别见[修改保存在哪里](#修改保存在哪里)。

## 简要步骤

1. 选中一栋房子，点 **Edit house data**。
2. **Style** 页：选一个起始风格，给新风格起名，改颜色、屋顶、窗。
3. **Room sizes** 页：修改任意房间类型的目标面积。
4. 点 **Save and restyle this house**（只换风格）或 **Save and regenerate this house**（连房间一起重新规划）。
5. 等几分钟，点 **Show it here**。

## 第 1 步：打开编辑器

在 **☰ Buildings list** 里选一栋住宅，再点工具栏上的 **Edit house data**（1）。这个按钮只对住宅显示；高层住宅的
立面在 **Regenerate…** 里选。

![Edit house data 按钮](img/guide/data-01-button.jpg)

面板会盖在模型上方：

![Edit house data 面板](img/guide/data-02-panel.jpg)

| # | 说明 |
|---|---|
| 1 | **Start from the style**（起始风格）：一开始是当前房子的风格。你自己做的风格排在最上面，标着 *(yours)*。 |
| 2 | **Save as a new style called …**（另存为新风格，默认）：做一个属于你的新风格，内置风格保持不变。**Change … itself**（直接修改该风格）：之后用这个风格重建的每栋房子都会变。 |
| 3 | **草图**：按你的数字画出的一栋两层住宅的正立面。边改边变，保存前就能看到效果。 |
| 4 | **Style**（风格）和 **Room sizes**（房间面积）两个标签页。 |

## 第 2 步：修改风格

在 **Style** 页往下滚，字段分为 Colours（颜色）、Shape（形体）、Windows（窗）、Materials（材料）四组。

![修改颜色、屋顶和窗](img/guide/data-03-style.jpg)

1. 草图会跟着每一处修改变化：这里是蓝色墙面、40° 的红色四坡顶，窗也加宽了。
2. 改过的字段会变成**粗体并带一个小圆点**。
3. **↺** 把这一项恢复成内置值（鼠标悬停可以看到内置值是多少）。
4. 底部的汇总列出目前改过的所有内容。

各字段的含义：

| 分组 | 字段 | 范围 | 说明 |
|---|---|---|---|
| Colours | Walls（墙面）、Trim（装饰线）、Roof（屋顶） | 任意颜色 | 装饰线包括窗框、门廊柱、檐口等。 |
| Colours | Shutters（百叶窗） | 颜色或 *none* | 勾选 **none** 表示不要百叶窗。 |
| Shape | Roof shape（屋顶形式） | side gable 侧山墙、front gable 正山墙、cross gable 十字山墙、hip 四坡、low gable 低坡山墙、saltbox 盐盒式、shed 单坡、mansard 孟莎式、gambrel 复折式（谷仓顶）、A-frame A 字形、flat 平顶 | 屋顶由轮廓的直骨架算法生成，所以每个翼楼都有自己的屋顶。 |
| Shape | Roof pitch（屋顶坡度） | 0–72° | 越陡屋顶越高。低于约 18°（4:12）对沥青瓦来说偏缓；右侧面板会写出每块屋顶的坡度类别。 |
| Shape | Eave overhang（挑檐） | 0–1.5 m | |
| Shape | Storey height（层高） | 2.6–4.5 m | 楼面到楼面。楼梯也会随之变化（踏步更多）。 |
| Shape | Floor above ground（室内地坪高出地面） | 0–1.5 m | 架高的房子立在墩柱上，会加入口台阶。 |
| Windows | Window type（窗型） | sash 上下推拉、casement 平开、French 落地、arched 拱形、lancet 尖拱、ribbon 带形、industrial 工业风 | |
| Windows | 宽、高、窗台高、间距 | 米 | 墙上放不下的窗会被省略。检查要求每个居室都有窗，每间卧室都有一扇够大的逃生窗（IRC R310），所以窗台别太高、窗别太小。 |
| Materials | 墙面材料、屋面材料、门廊柱、门廊栏杆 | 下拉选择 | |

## 第 3 步：修改房间面积（可选）

打开 **Room sizes** 页（1）。每一行是一种房间，列出内置目标面积和你的值。

![房间面积](img/guide/data-04-rooms.jpg)

输入新面积（2），这一行会变粗，底部汇总（3）里也会列出来。

**这些是目标值，不是精确尺寸。** 规划器会把同一层所有房间按比例一起缩放，直到填满房子的轮廓，所以卧室变大，
别的房间就会变小；房子不会超出地图上的轮廓。各层有几间卧室等**数量**在 **Regenerate…** 里设置，不在这里。

房间面积只有在房子被重新规划时才起作用：用 **Save and regenerate this house**（或 Regenerate，或生成新区域）。
只换风格（restyle）会保留原来的房间。

## 第 4 步：保存并应用

![保存并应用](img/guide/data-05-save.jpg)

| # | 按钮 | 作用 |
|---|---|---|
| 1 | **Save only**（仅保存） | 写入你的文件，不重建任何房子；之后生成、换风格或重新生成的房子都会用它。 |
| 2 | **Save and restyle this house**（保存并给这栋房子换风格） | 保存，然后用你的风格重建当前房子，**房间不变**。看风格效果最快的方法。 |
| 3 | **Save and regenerate this house**（保存并重新生成这栋房子） | 保存，然后按你的房间面积和风格，从轮廓**重新规划**整栋房子。 |
| 4 | **Reset all**（全部重置） | 连按两次：清空你的文件，所有房子恢复使用内置值。 |

进度框会显示运行情况（1）：在浏览器里换风格约 2 分钟（用 `npm run app` 约 1 分钟），重新生成每个方案约 10 分钟。
在浏览器里第一次运行时，会先询问再下载生成器。期间可以继续浏览，但请不要关闭标签页。同一时间只运行一个请求。

![正在运行](img/guide/data-06-running.jpg)

显示 **Done** 后点 **Show it here**。新房子会加到列表里原房子的旁边（原房子不会被覆盖），并带有自己的设计检查：

![前后对比：内置 Craftsman 与 "My craftsman"](img/guide/data-07-before-after.jpg)

如果某项检查没通过（例如卧室的窗太小或太高、无法作为逃生窗），右侧面板会写明是哪一项；改一下数值再应用即可。

## 修改保存在哪里

| 查看器 | 你的修改 | 应用修改 |
|---|---|---|
| 浏览器里（GitHub Pages） | 保存在这个浏览器的网站存储里；面板底部的 **Download them as house-data.json** 可以下载一份 | 在网页里运行；新房子保存在这个浏览器里（见 [README](../README.zh-CN.md#在浏览器里使用)） |
| 本机 `npm run app` | 保存在本地仓库的 `architecture/data/house-data.json` | 在本机运行；新房子加到 `architecture/areas/` |

要把浏览器里的修改搬到仓库里，下载后另存为 `architecture/data/house-data.json` 即可。

## 你的文件

文件只记录你改过的部分：

```json
{
 "styles": {
  "my_craftsman": {
   "based_on": "craftsman",
   "name": "My craftsman",
   "walls": "#5d7f94",
   "trim": "#f3ead8",
   "roofc": "#7a3b2b",
   "roof": "hip",
   "pitch": 40,
   "window.w": 1.3
  },
  "cape_cod": { "shutters": "#7a2e2e" }
 },
 "rooms": { "bedroom": 15, "living": 24 }
}
```

- `styles` 下的键如果是**内置风格**（如上面的 `cape_cod`），就是修改这个风格。
- **新的键**（如 `my_craftsman`）是新风格，必须写 `based_on`（以哪个内置风格为基础），可以写 `name`（列表里显示的名字）。
  键只能用小写字母和 `_`。
- `rooms` 设置以下房间的目标面积（m²）：`living` 客厅、`dining` 餐厅、`kitchen` 厨房、`master` 主卧、`bedroom` 卧室、
  `bathroom` 卫生间、`wc` 厕所、`study` 书房、`utility` 洗衣/杂物间、`foyer` 门厅、`storage` 储藏室、`garage` 车库。
- 字段名：`walls`、`trim`、`roofc`、`shutters`（`"none"` 表示没有）、`roof`、`pitch`、`eave`、`storey`、`raise_`、
  `window.kind`、`window.w`、`window.h`、`window.sill`、`window.spacing`、`cladding`、`roofmat`、`porch.posts`、`porch.rail`。

也可以手动编辑这个文件。读取时每个值都会被检查：超出范围的数字会被截到范围内，不认识的键会被跳过并在日志里提示，
所以写错一个字不会让生成失败。可以用下面的命令查看文件实际改了什么：

```sh
python architecture/pipeline/housedata.py --check
```

`architecture/data/house-data.example.json` 就是上面这个示例。想分享你的风格，把这个文件提交到仓库即可：别人拉取后就能用，
运行 `python architecture/build_viewer.py` 后，发布的查看器里也会列出这些风格。

## 没有浏览器生成器的副本

如果查看器副本没有打包 `gen/`（例如只运行了 `python architecture/build_viewer.py`，再当作普通网页打开），它就不能
生成。编辑器会换成 **Download house-data.json**（1，下载文件），并给出要运行的命令（2）：

![没有浏览器生成器的副本里的编辑器](img/guide/data-08-static.jpg)

1. 下载文件，放到你本地仓库的 `architecture/data/house-data.json`。
2. 激活 `.venv` 后运行显示的命令，例如：

   ```sh
   python architecture/pipeline/run_request.py --restyle examples quailoak-s1 my_craftsman
   ```

3. 用 `npm run app` 打开（或运行 `python architecture/build_viewer.py` 后刷新页面）查看结果。

## 常见问题

**修改会影响已经生成的房子吗？** 不会。房子保持生成时的样子，直到你给它换风格或重新生成。

**改了内置风格，怎么改回去？** 逐项点 **↺**，或者在文件里删掉这个风格的条目，或者点 **Reset all**。

**能用这种方式做高层住宅的立面吗？** 暂时不能。高层住宅的五种立面在 **Regenerate…** 里选，定义在
`architecture/highrise/highrise/facade.py`。

**内置值在哪里？** 风格在 `architecture/pipeline/styles.py`，房间面积在 `architecture/pipeline/programs.py`（`BASE`）。
你的文件由 `architecture/pipeline/housedata.py` 叠加在它们之上。
