#!/bin/zsh
# sheng-ctl: Xiaomi Pad 6S Pro (sheng) UniXNU runtime tuning & diagnostics console
set -u

typeset -a PARAMS=(
  "kb|kern.unixnu_kb_backlight|键盘背光亮度|0..100 (0=关)"
  "power|kern.unixnu_power_mode|平台性能模式|0=自动, 1=省电, 2=高性能"
  "charge|kern.unixnu_charge_limit|电池充电上限|0=不限制, 60..95 (%)"
  "led|kern.unixnu_led_mode|前置隐私绿灯|0=自动, 1=常灭, 2=常亮"
  "bright_save|kern.unixnu_bright_save|亮屏空闲省电|0=关, 1=Wave B1"
  "panel_park|kern.unixnu_panel_off_park|息屏绑核省电|0=关, 1=E核(0x07), 2=仅CPU0"
  "panel_bias|kern.unixnu_panel_bias_sleep|息屏断面板偏置|0=保持, 1=仅休眠, 2=每次息屏"
  "disp_standby|kern.unixnu_disp_standby|显示管线待机|0=关, 1=audit, 2=soft, 3=clkgate"
  "psci_idle|kern.unixnu_psci_idle|ArmCpu PSCI空闲|0=关, 1=息屏, 2=自适应, 3=canary, 4=parked"
  "sleep_psci|kern.unixnu_sleep_psci|深度休眠PSCI|0=WFI, 0x41000044=簇断电"
  "ufs_ah8|kern.unixnu_ufs_ah8|UFS自动休眠(ms)|0=关, 1..1000"
  "ufs_readv|kern.unixnu_ufs_readv|UFS流水线读|0=单槽, 1=多槽流水线"
  "wifi_aspm|kern.unixnu_wifi_aspm|Wi-Fi PCIe ASPM|0=关, 1=L1"
  "wifi_sleep|kern.unixnu_wifi_sleep_off|休眠Wi-Fi策略|0=保持, 1=关射频, 2=加MHI M3"
  "awdl_rx|kern.unixnu_awdl_rxcfg|AWDL接收环配置|整数测试项"
)

get_val() {
  local val
  if val=$(sysctl -n "$1" 2>/dev/null); then
    print -r -- "$val"
  else
    print -r -- "N/A"
  fi
}

apply_sysctl() {
  local key="$1" val="$2"
  if [[ "$EUID" -eq 0 ]]; then
    sysctl -w "${key}=${val}"
  else
    sudo sysctl -w "${key}=${val}"
  fi
}

resolve_key() {
  local input="$1"
  local row short sysctl_name label hint
  for row in "${PARAMS[@]}"; do
    IFS='|' read -r short sysctl_name label hint <<< "$row"
    if [[ "$input" == "$short" || "$input" == "$sysctl_name" ]]; then
      print -r -- "$sysctl_name"
      return 0
    fi
  done
  if [[ "$input" == kern.unixnu_* ]]; then
    print -r -- "$input"
    return 0
  fi
  return 1
}

show_status() {
  print ""
  print "==================== Xiaomi Pad 6S Pro (sheng) 运行时参数 ===================="
  printf "%-3s %-13s %-28s %-8s %s\n" "No" "简称" "Sysctl" "当前值" "说明 / 范围"
  print "------------------------------------------------------------------------------"
  local i=1 row short sysctl_name label hint val
  for row in "${PARAMS[@]}"; do
    IFS='|' read -r short sysctl_name label hint <<< "$row"
    val=$(get_val "$sysctl_name")
    printf "%-3d %-13s %-28s %-8s %s (%s)\n" "$i" "$short" "$sysctl_name" "$val" "$label" "$hint"
    ((i++))
  done
  print "=============================================================================="
}

show_diag() {
  print ""
  print "==================== 实时硬件诊断 (UniXNU sheng) ===================="
  print "[电源策略] $(get_val kern.unixnu_pm_settings)"
  print "[电池充电] $(get_val kern.unixnu_charger_diag)"
  print "[CPU 调频] $(get_val kern.unixnu_cpufreq)"
  print "[显示/GPU]"
  get_val kern.unixnu_disp_diag
  print "[FairPlay] $(get_val kern.unixnu_fairplay_diag)"
  print "[Wi-Fi 最近日志]"
  get_val kern.unixnu_wifi_log | tail -n 8
  print "====================================================================="
}

watch_diag() {
  print "进入实时监控模式（每 2 秒刷新，按 Ctrl+C 退出）..."
  trap 'return 0' INT
  while true; do
    clear
    print "=== Sheng 实时监控 ($(date '+%H:%M:%S')) — Ctrl+C 返回 ==="
    print "[电源] $(get_val kern.unixnu_pm_settings)"
    print "[电池] $(get_val kern.unixnu_charger_diag)"
    print "[CPU ] $(get_val kern.unixnu_cpufreq)"
    print "[GPU / 显示]"
    get_val kern.unixnu_disp_diag
    sleep 2
  done
}

apply_preset() {
  case "$1" in
    balanced|p1)
      print "应用预设: 均衡日常 (power=0, bright_save=1, kb=30)"
      apply_sysctl kern.unixnu_power_mode 0
      apply_sysctl kern.unixnu_bright_save 1
      apply_sysctl kern.unixnu_kb_backlight 30
      ;;
    perf|p2)
      print "应用预设: 性能测试 (power=2, bright_save=0)"
      apply_sysctl kern.unixnu_power_mode 2
      apply_sysctl kern.unixnu_bright_save 0
      ;;
    eco|p3)
      print "应用预设: 省电续航 (power=1, bright_save=1, charge=80, kb=15)"
      apply_sysctl kern.unixnu_power_mode 1
      apply_sysctl kern.unixnu_bright_save 1
      apply_sysctl kern.unixnu_charge_limit 80
      apply_sysctl kern.unixnu_kb_backlight 15
      ;;
    *)
      print "未知预设: $1 (可选: balanced / perf / eco)"
      return 1
      ;;
  esac
}

interactive_menu() {
  while true; do
    show_status
    print "快捷操作: [1-${#PARAMS[@]}] 修改对应参数 | [p1] 均衡 | [p2] 高性能 | [p3] 省电 | [d] 硬件诊断 | [w] 实时监控 | [q] 退出"
    printf "请输入指令: "
    local choice
    read -r choice || break
    case "$choice" in
      q|Q|exit) break ;;
      d|D)
        show_diag
        printf "\n按回车继续..."
        read -r _
        ;;
      w|W)
        watch_diag
        trap - INT
        ;;
      p1|p2|p3)
        apply_preset "$choice"
        ;;
      *)
        if [[ "$choice" == <-> ]] && (( choice >= 1 && choice <= ${#PARAMS[@]} )); then
          local row="${PARAMS[$choice]}" short sysctl_name label hint cur new_val
          IFS='|' read -r short sysctl_name label hint <<< "$row"
          cur=$(get_val "$sysctl_name")
          print ""
          print "修改: ${label} (${sysctl_name})"
          print "当前值: ${cur} | 可选范围: ${hint}"
          printf "输入新值 (留空取消): "
          read -r new_val
          if [[ -n "$new_val" ]]; then
            apply_sysctl "$sysctl_name" "$new_val" || print "设置失败（请检查数值范围或当前内核是否支持该项）"
          fi
        else
          print "无效输入: $choice"
        fi
        ;;
    esac
  done
}

usage() {
  cat <<EOF
用法: sheng-ctl [子命令]
  (无参数)                    进入交互式参数调节控制台
  status                      显示所有可调参数当前值
  diag                        显示电池/GPU/CPU/电源/Wi-Fi 实时诊断
  watch                       每 2 秒实时刷新监控
  kb <0..100>                 设置键盘背光亮度
  power <0|1|2>               设置性能模式 (0=自动, 1=省电, 2=高性能)
  charge <0|60..95>           设置充电上限
  led <0|1|2>                 设置前置绿灯 (0=自动, 1=灭, 2=亮)
  preset <balanced|perf|eco>  一键应用预设
  set <简称|sysctl> <值>      设置任意参数 (例如: sheng-ctl set ufs_ah8 10)
EOF
}

if [[ $# -eq 0 ]]; then
  interactive_menu
  exit 0
fi

case "$1" in
  status|st) show_status ;;
  diag) show_diag ;;
  watch) watch_diag ;;
  preset) [[ $# -ge 2 ]] && apply_preset "$2" || usage ;;
  set)
    if [[ $# -lt 3 ]]; then usage; exit 1; fi
    target=$(resolve_key "$2") || { print "未知参数: $2"; exit 1; }
    apply_sysctl "$target" "$3"
    ;;
  -h|--help|help) usage ;;
  *)
    if [[ $# -ge 2 ]] && target=$(resolve_key "$1"); then
      apply_sysctl "$target" "$2"
    else
      usage
      exit 1
    fi
    ;;
esac