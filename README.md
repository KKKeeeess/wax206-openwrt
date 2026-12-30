# Netgear WAX206 — ImmortalWrt 24.10 定制固件（240 MB 大分区 + WED 硬件加速）

本项目基于 **ImmortalWrt `openwrt-24.10`**（Linux 6.6 内核）通过 GitHub Actions 自动云编译 **Netgear WAX206**（MT7622 + MT7915E + RTL8221B 2.5G WAN）定制固件。

---

## 核心特性

* **系统与内核**：ImmortalWrt `openwrt-24.10`（Linux 6.6 内核，原生 `fw4` / `nftables` 防火墙，中文 LuCI 界面）
* **2.5G WAN 口支持**：集成 `kmod-phy-realtek`，原生支持 RTL8221B 2.5G WAN 口（100M / 1G / 2.5G 自适应协商）
* **开源 `mt76` 驱动 + 默认开启 WED**：预置 `/etc/modules.d/99-mt7915e-wed`（`options mt7915e wed_enable=Y`），配合硬件流量分载实现低 CPU 占用无线转发
* **240 MB 超大 UBI 分区**：充分利用 WAX206 的 256 MB SPI-NAND 闪存，彻底解决默认分区空间紧张问题

---

## 内置插件说明

| 分类 | 插件 | 主要作用 |
| :--- | :--- | :--- |
| **异地组网 / VPN** | **Tailscale** | 基于 WireGuard 的零配置异地组网，无需公网 IP 即可随时访问家中设备 |
| **异地组网 / VPN** | **WireGuard** | 轻量高速 VPN，低延迟省电（适合具备公网 IPv4/IPv6 的宽带环境） |
| **异地组网 / VPN** | **OpenVPN** | 经典高兼容性 VPN，支持复杂网络环境穿透 |
| **全屋代理分流** | **PassWall** | 轻量稳定的全屋分流插件，内置 `Xray` 与 `Sing-Box` 核心 |
| **全屋代理分流** | **OpenClash** | 基于 Clash / Mihomo 核心的规则分流插件，可视化策略组丰富 |
| **去广告与 DNS** | **AdGuardHome** | 局域网级 DNS 去广告与追踪拦截，附带独立 Web 面板与 LuCI 入口 |
| **基础与诊断** | **LuCI (HTTPS/中文)**、`htop`、`curl`、`ethtool` | 网页管理后台及常用终端监控、网口速率诊断工具 |

> **注意**：`PassWall` 与 `OpenClash` 功能重叠，实际使用时**请只启用其中一个**，切勿同时开启以免防火墙与 DNS 规则冲突导致断网。

---

## 闪存分区调整说明（240 MB 大分区）

WAX206 物理闪存为 **256 MB SPI-NAND**（`0x10000000`）。本固件通过 [`scripts/patch-wax206.py`](scripts/patch-wax206.py) 在编译期调整 `mt7622-netgear-wax206.dts` 分区表：

* **前部关键分区完全保留不动**（`0x00000000` – `0x002c0000`，共 2.75 MB）：
  * `Preloader`、`ATF`、`Bootloader`、`Config`、`Factory`（每台机器唯一的 Wi-Fi 射频校准数据）
* **固件主分区扩容**（`0x002c0000` – `0x0f8c0000`，共 246 MB）：
  * `kernel`：6 MB（`0x00600000`）
  * `ubi`：**240 MB**（`0x0f000000`，进系统后扣除系统只读镜像与 UBI 磨损均衡开销，仍有充裕的 `/overlay` 可写空间）
* **末尾安全预留**：距离 256 MB 边界保留 **7.25 MB**（`0x0f8c0000` – `0x10000000`），避开联发科 `BMT-v2` 坏块管理表。

---

## 刷机前必做与升级步骤

### 1. 备份原厂 `Factory` 分区（防变砖保命）
在刷入任何第三方或大分区固件前，强烈建议通过 SSH 将 `mtd4`（`factory`）备份到电脑保存：
```bash
ssh root@<路由器IP> "dd if=/dev/mtd4" > ~/Desktop/wax206_factory_mtd4.bin
```

### 2. 下载固件
前往本仓库的 [**Releases**](../../releases) 页面下载最新固件：
* **已是 OpenWrt / ImmortalWrt 系统升级**：下载 `*-netgear_wax206-squashfs-sysupgrade.bin`
* **内存临时恢复/过渡系统**：`*-netgear_wax206-initramfs-recovery.itb`

### 3. 刷入固件
* **跨大版本（如从 18.06 闭源版升级）必须不保留配置**！
  * Web 后台：**系统 → 备份/升级 → 刷写新的固件**，上传 `sysupgrade.bin` 并**取消勾选“保留配置”**。
  * 或 SSH 命令行刷入：
    ```bash
    sysupgrade -n /tmp/immortalwrt-mediatek-mt7622-netgear_wax206-squashfs-sysupgrade.bin
    ```
* **体积提示**：如果从旧的 76 MB（`ubi` 70 MB）分区直接升级，请先确认 `sysupgrade.bin` 小于 68 MB；若超过 68 MB，请先通过 `initramfs-recovery.itb` 启动进入带 240 MB 新分区表的临时系统，再刷入 `sysupgrade.bin`。

### 4. 刷机后必做设置
刷完重启后，默认管理地址为 **`192.168.1.1`**（账号 `root`，密码默认为空）：
1. **开启硬件加速**：进入 **网络 → 防火墙**，勾选 **软件流量分载** 与 **硬件流量分载**（WED 已默认启用，可在 SSH 下用 `cat /sys/module/mt7915e/parameters/wed_enable` 确认输出 `Y`）。
2. **设置 Wi-Fi 地区码**：进入 **网络 → 无线**，将 2.4G 和 5G 国家代码设为 **`US`** 或 **`CN`**，避免默认 `00` 导致发射功率受限。
3. **验证大分区**：SSH 执行 `df -h` 确认 `/overlay` 扩容生效。

---

## 二次定制与云编译

仓库核心文件结构：
* `wax206.config`：精简版插件清单（增减插件只需修改此文件）
* `scripts/patch-wax206.py`：240 MB 分区扩容及 `IMAGE_SIZE` 补丁脚本
* `.github/workflows/build-wax206.yml`：GitHub Actions 全自动云编译并发布 Release 工作流

如需增减插件：直接编辑 `wax206.config`，然后进入仓库 **Actions → Build ImmortalWrt 24.10 for WAX206 → Run workflow** 即可自动编出新固件并发布到 Releases。
