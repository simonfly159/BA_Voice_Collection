#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本 - 验证碧蓝档案语音爬取工具V4功能
"""

import sys
import subprocess
import os

# 添加src目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_imports():
    """测试必要的模块是否可以导入"""
    print("=" * 60)
    print("测试模块导入")
    print("=" * 60)

    modules = [
        ('requests', '网络请求'),
        ('tqdm', '进度条'),
        ('playwright', '浏览器自动化'),
    ]

    all_ok = True
    for module, desc in modules:
        try:
            __import__(module)
            print(f"✓ {module:15s} - {desc}")
        except ImportError:
            print(f"✗ {module:15s} - {desc} (未安装)")
            all_ok = False

    return all_ok


def test_playwright_browser():
    """测试Playwright浏览器是否安装"""
    print("\n" + "=" * 60)
    print("测试Playwright浏览器")
    print("=" * 60)

    try:
        from playwright.sync_api import sync_playwright

        # 导入配置文件中的设置
        from ba_voice_crawler import BROWSER_EXECUTABLE_PATH, BROWSER_CHANNEL, BROWSER_HEADLESS

        with sync_playwright() as p:
            try:
                browser_kwargs = {
                    "headless": BROWSER_HEADLESS,
                }

                if BROWSER_EXECUTABLE_PATH and os.path.exists(BROWSER_EXECUTABLE_PATH):
                    browser_kwargs["executable_path"] = BROWSER_EXECUTABLE_PATH
                    print(f"  使用浏览器路径: {BROWSER_EXECUTABLE_PATH}")

                if BROWSER_CHANNEL:
                    browser_kwargs["channel"] = BROWSER_CHANNEL
                    print(f"  使用浏览器通道: {BROWSER_CHANNEL}")

                browser = p.chromium.launch(**browser_kwargs)
                browser.close()
                print("✓ Chromium浏览器已安装并可正常启动")
                return True
            except Exception as e:
                print(f"✗ Chromium浏览器启动失败: {e}")
                print("\n  请检查:")
                print("  1. 浏览器路径是否正确（修改 BROWSER_EXECUTABLE_PATH）")
                print("  2. 运行: playwright install chromium")
                return False
    except ImportError:
        print("✗ Playwright未安装")
        return False


def test_ffmpeg():
    """测试FFmpeg是否安装"""
    print("\n" + "=" * 60)
    print("测试FFmpeg")
    print("=" * 60)

    try:
        result = subprocess.run(['ffmpeg', '-version'],
                              capture_output=True,
                              text=True,
                              timeout=10)
        if result.returncode == 0:
            version = result.stdout.split('\n')[0]
            print(f"✓ FFmpeg已安装")
            print(f"  {version}")
            return True
        else:
            print("✗ FFmpeg未正确安装")
            return False
    except FileNotFoundError:
        print("✗ FFmpeg未安装（可选，但推荐安装）")
        print("  下载地址: https://ffmpeg.org/download.html")
        print("  安装后请将bin目录添加到系统PATH")
        return False
    except Exception as e:
        print(f"✗ 检查FFmpeg时出错: {e}")
        return False


def test_network():
    """测试网络连接"""
    print("\n" + "=" * 60)
    print("测试网络连接")
    print("=" * 60)

    try:
        import requests
        response = requests.get('https://www.gamekee.com', timeout=10)
        if response.status_code == 200:
            print("✓ 可以连接到GameKee网站")
            return True
        else:
            print(f"✗ GameKee网站返回状态码: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ 无法连接到GameKee网站: {e}")
        return False


def test_crawler():
    """测试爬取功能（日文和中文）"""
    print("\n" + "=" * 60)
    print("测试爬取功能（日文+中文双语）")
    print("=" * 60)

    try:
        from ba_voice_crawler import get_role_voices

        print("正在测试获取角色数据（角色ID: 90627，玛丽）...")
        print("这可能需要几秒钟...")

        role_name, jp_voices, cn_voices = get_role_voices(90627)

        if role_name and (jp_voices or cn_voices):
            print(f"✓ 成功获取角色数据")
            print(f"  角色名称: {role_name}")
            print(f"  日配语音: {len(jp_voices)} 条")
            print(f"  中配语音: {len(cn_voices)} 条")

            # 显示第一条日文语音
            if jp_voices:
                print(f"\n  第一条日配语音:")
                print(f"    分类: {jp_voices[0]['category']}")
                print(f"    标题: {jp_voices[0]['title']}")
                print(f"    文本: {jp_voices[0]['text'][:50]}...")
                print(f"    音频: {jp_voices[0]['audio_url'][:60]}...")

            # 显示第一条中文语音
            if cn_voices:
                print(f"\n  第一条中配语音:")
                print(f"    分类: {cn_voices[0]['category']}")
                print(f"    标题: {cn_voices[0]['title']}")
                print(f"    文本: {cn_voices[0]['text'][:50]}...")
                print(f"    音频: {cn_voices[0]['audio_url'][:60]}...")

            return True
        else:
            print("✗ 未能获取角色数据")
            return False

    except Exception as e:
        print(f"✗ 测试爬取功能时出错: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_config():
    """测试配置是否正确"""
    print("\n" + "=" * 60)
    print("测试配置文件")
    print("=" * 60)

    try:
        from ba_voice_crawler import BROWSER_EXECUTABLE_PATH, BROWSER_CHANNEL, BROWSER_HEADLESS

        print("当前配置:")
        print(f"  BROWSER_EXECUTABLE_PATH: {BROWSER_EXECUTABLE_PATH}")
        print(f"  BROWSER_CHANNEL: {BROWSER_CHANNEL}")
        print(f"  BROWSER_HEADLESS: {BROWSER_HEADLESS}")

        if BROWSER_EXECUTABLE_PATH:
            if os.path.exists(BROWSER_EXECUTABLE_PATH):
                print("✓ 浏览器路径存在")
                return True
            else:
                print("✗ 浏览器路径不存在，请修改配置")
                return False
        else:
            print("ℹ 使用Playwright自带浏览器（未指定路径）")
            return True

    except Exception as e:
        print(f"✗ 读取配置失败: {e}")
        return False


def main():
    """主函数"""
    print("\n")
    print("█" * 60)
    print("█" + " " * 58 + "█")
    print("█" + "  碧蓝档案语音爬取工具V4 - 功能测试".center(54) + "█")
    print("█" + "  只生成无情绪标注数据集".center(54) + "█")
    print("█" + " " * 58 + "█")
    print("█" * 60)
    print("\n")

    results = []

    # 运行所有测试
    results.append(("模块导入", test_imports()))
    results.append(("配置文件", test_config()))
    results.append(("Playwright浏览器", test_playwright_browser()))
    results.append(("FFmpeg", test_ffmpeg()))
    results.append(("网络连接", test_network()))
    results.append(("爬取功能", test_crawler()))

    # 显示测试结果汇总
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)

    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{name:20s}: {status}")

    # 检查是否所有测试都通过
    all_passed = all(result for _, result in results)

    print("\n" + "=" * 60)
    if all_passed:
        print("✓ 所有测试通过！工具可以正常使用。")
    else:
        print("✗ 部分测试未通过，请根据提示修复问题。")
        print("\n常见问题:")
        print("  1. 如果模块导入失败，请运行: pip install requests tqdm playwright")
        print("  2. 如果浏览器测试失败，请检查 BROWSER_EXECUTABLE_PATH 配置")
        print("  3. 如果FFmpeg测试失败，可以忽略（但推荐安装）")
        print("  4. 如果网络测试失败，请检查网络连接")
    print("=" * 60)

    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(main())
