#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GameKee碧蓝档案WIKI角色语音爬取工具 V4
用于提取角色的日文和中文配音及文本，生成语音数据集

更新内容:
1. 支持同时下载多个角色
2. 同时下载日文和中文配音及文本到同一个文件夹
3. 提取"官翻"文本（第5列）而非翻译器文本（第3列）
4. 音频开始和结束处添加0.5秒空白
5. 只生成无情绪标注的数据集

使用方法:
1. 安装依赖: pip install requests tqdm playwright
2. 安装playwright浏览器: playwright install chromium
3. 运行: python ba_voice_crawler.py --roles 90627 59934 67658
"""

# ==================== 配置区域 ====================
# Playwright浏览器配置路径
# 请根据你的系统修改此路径：
# Windows默认Chrome路径: r"C:\Program Files\Google\Chrome\Application\chrome.exe"
# Windows默认Edge路径: r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
# macOS默认Chrome路径: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
# Linux默认Chrome路径: "/usr/bin/google-chrome"
BROWSER_EXECUTABLE_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# 浏览器通道配置 (可选值: "chrome", "msedge", "chromium", None)
BROWSER_CHANNEL = "chrome"

# 是否使用无头模式 (True = 不显示浏览器窗口, False = 显示窗口便于调试)
BROWSER_HEADLESS = True
# ==================== 配置区域结束 ====================

import requests
import json
import re
import os
import sys
import time
import subprocess
import random
from urllib.parse import urljoin, urlparse
from pathlib import Path
from tqdm import tqdm


def get_role_voices(role_id):
    """
    使用Playwright获取角色语音数据（日文和中文）

    Args:
        role_id: 角色ID

    Returns:
        tuple: (角色名称, 日文语音数据列表, 中文语音数据列表)
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("请先安装playwright: pip install playwright")
        print("然后安装浏览器: playwright install chromium")
        return None, [], []

    jp_voices = []
    cn_voices = []
    role_name = ""

    with sync_playwright() as p:
        # 使用配置文件中的路径
        browser_kwargs = {
            "headless": BROWSER_HEADLESS,
        }

        # 如果配置了浏览器路径，则使用
        if BROWSER_EXECUTABLE_PATH and os.path.exists(BROWSER_EXECUTABLE_PATH):
            browser_kwargs["executable_path"] = BROWSER_EXECUTABLE_PATH

        # 如果配置了浏览器通道，则使用
        if BROWSER_CHANNEL:
            browser_kwargs["channel"] = BROWSER_CHANNEL

        browser = p.chromium.launch(**browser_kwargs)

        context = browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        )

        page = context.new_page()

        # 访问页面
        print(f"正在访问角色页面: {role_id}...")
        page.goto(f'https://www.gamekee.com/ba/tj/{role_id}.html', wait_until='domcontentloaded')
        page.wait_for_timeout(5000)

        # 获取ba-page组件的detail数据
        result = page.evaluate("""
            () => {
                const el = document.querySelector('.ba-page');
                if (el && el.__vue__ && el.__vue__.$data && el.__vue__.$data.detail) {
                    const detail = el.__vue__.$data.detail;
                    return {
                        id: detail.id,
                        title: detail.title,
                        content_json: detail.content_json
                    };
                }
                return null;
            }
        """)

        browser.close()

        if not result:
            print("未获取到角色数据")
            return None, [], []

        role_name = result['title']

        # 解析content_json
        content_data = json.loads(result['content_json'])
        baseData = content_data.get('baseData', [])

        # 提取日文和中文语音数据
        # 数据结构：
        # [0] 分类, [1] 标题, [2] 日文, [3] 翻译器中文（不需要）, [4] 日配音频,
        # [5] 官翻中文（需要）, [6] 中配音频（.ogg）, [7] 额外音频
        for row in baseData:
            if len(row) < 8:
                continue

            # 获取各列数据
            category = row[0].get('value', '') if len(row) > 0 else ''
            title = row[1].get('value', '') if len(row) > 1 else ''
            jp_text = row[2].get('value', '') if len(row) > 2 else ''
            # 第3列是翻译器文本，跳过
            jp_audio = row[4].get('value', '') if len(row) > 4 else ''
            # 第5列是"官翻"文本
            official_text = row[5].get('value', '') if len(row) > 5 else ''
            # 第6列是中配音频
            cn_audio = row[6].get('value', '') if len(row) > 6 else ''
            extra_audio = row[7].get('value', '') if len(row) > 7 else ''

            # 提取日配（第4列）
            if isinstance(jp_audio, str) and jp_audio.endswith('.ogg'):
                if jp_text:  # 确保有日文文本
                    if jp_audio.startswith('//'):
                        jp_audio = 'https:' + jp_audio

                    jp_voices.append({
                        'category': category,
                        'title': title,
                        'text': jp_text.strip(),
                        'audio_url': jp_audio,
                        'role_id': role_id,
                        'role_name': role_name,
                        'language': 'jp'
                    })

            # 提取中配（第6列）
            if isinstance(cn_audio, str) and cn_audio.endswith('.ogg'):
                text = official_text if official_text else ''

                if text:  # 确保有中文文本
                    if cn_audio.startswith('//'):
                        cn_audio = 'https:' + cn_audio

                    cn_voices.append({
                        'category': category,
                        'title': title,
                        'text': text.strip(),
                        'jp_text': jp_text.strip() if jp_text else '',
                        'audio_url': cn_audio,
                        'role_id': role_id,
                        'role_name': role_name,
                        'language': 'cn'
                    })

    return role_name, jp_voices, cn_voices


def download_audio(audio_url, output_path, headers, max_retries=3):
    """
    下载音频文件（带重试机制）
    """
    download_headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'audio/webm,audio/ogg,audio/wav,audio/*;q=0.9,application/ogg;q=0.7,video/*;q=0.6,*/*;q=0.5',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'identity',
        'Referer': 'https://www.gamekee.com/',
        'Origin': 'https://www.gamekee.com',
        'Connection': 'keep-alive',
        'Sec-Fetch-Dest': 'audio',
        'Sec-Fetch-Mode': 'no-cors',
        'Sec-Fetch-Site': 'cross-site',
        'Pragma': 'no-cache',
        'Cache-Control': 'no-cache',
    }

    session = requests.Session()

    for attempt in range(max_retries):
        try:
            if attempt > 0:
                delay = 1.5 ** attempt + random.uniform(0, 1)
                print(f"  等待 {delay:.1f} 秒后重试...")
                time.sleep(delay)

            response = session.get(
                audio_url,
                headers=download_headers,
                timeout=30,
                stream=True,
                allow_redirects=True
            )

            if response.status_code == 200:
                with open(output_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                return True

            elif response.status_code == 567:
                print(f"  567错误 (尝试 {attempt + 1}/{max_retries})")
                if attempt == max_retries - 1:
                    return download_with_playwright(audio_url, output_path)

            else:
                print(f"  HTTP错误 {response.status_code} (尝试 {attempt + 1}/{max_retries})")

        except requests.exceptions.RequestException as e:
            print(f"  请求异常 (尝试 {attempt + 1}/{max_retries}): {e}")

    return False


def download_with_playwright(audio_url, output_path):
    """使用Playwright作为备选下载方式"""
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            # 使用配置文件中的路径
            browser_kwargs = {
                "headless": BROWSER_HEADLESS,
            }

            if BROWSER_EXECUTABLE_PATH and os.path.exists(BROWSER_EXECUTABLE_PATH):
                browser_kwargs["executable_path"] = BROWSER_EXECUTABLE_PATH

            if BROWSER_CHANNEL:
                browser_kwargs["channel"] = BROWSER_CHANNEL

            browser = p.chromium.launch(**browser_kwargs)

            context = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            page = context.new_page()

            page.goto('https://www.gamekee.com/ba/', wait_until='networkidle')

            audio_data = None

            def handle_response(response):
                nonlocal audio_data
                if audio_url in response.url or urlparse(response.url).path.endswith('.ogg'):
                    try:
                        audio_data = response.body()
                    except:
                        pass

            page.on("response", handle_response)

            page.evaluate(f"""
                () => {{
                    fetch('{audio_url}', {{
                        headers: {{
                            'Referer': 'https://www.gamekee.com/',
                            'Accept': '*/*'
                        }}
                    }}).then(r => r.blob());
                }}
            """)

            page.wait_for_timeout(3000)
            browser.close()

            if audio_data:
                with open(output_path, 'wb') as f:
                    f.write(audio_data)
                return True

    except Exception as e:
        print(f"  Playwright备选下载也失败: {e}")

    return False


def add_silence_to_audio(input_path, output_path, silence_duration=0.5):
    """
    在音频开始和结束处添加静音
    """
    try:
        silence_file = input_path.parent / "silence.wav"

        cmd_silence = [
            'ffmpeg', '-y', '-f', 'lavfi', '-i',
            f'anullsrc=r=44100:cl=mono', '-t', str(silence_duration),
            '-acodec', 'pcm_s16le', '-ar', '44100', '-ac', '1',
            str(silence_file)
        ]

        result = subprocess.run(
            cmd_silence,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore',
            timeout=30
        )

        if result.returncode != 0:
            print(f"生成静音失败: {result.stderr[:200]}")
            return False

        concat_file = input_path.parent / "concat_list.txt"
        with open(concat_file, 'w', encoding='utf-8') as f:
            f.write(f"file '{silence_file.name}'\n")
            f.write(f"file '{input_path.name}'\n")
            f.write(f"file '{silence_file.name}'\n")

        cmd_concat = [
            'ffmpeg', '-y', '-f', 'concat', '-safe', '0',
            '-i', str(concat_file),
            '-acodec', 'pcm_s16le', '-ar', '44100', '-ac', '1',
            str(output_path)
        ]

        result = subprocess.run(
            cmd_concat,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore',
            timeout=60
        )

        silence_file.unlink(missing_ok=True)
        concat_file.unlink(missing_ok=True)

        if result.returncode == 0:
            return True
        else:
            print(f"拼接音频失败: {result.stderr[:200]}")
            return False

    except FileNotFoundError:
        print("警告: 未找到ffmpeg，无法添加静音")
        import shutil
        shutil.copy(input_path, output_path)
        return True
    except Exception as e:
        print(f"添加静音失败: {e}")
        import shutil
        shutil.copy(input_path, output_path)
        return True


def convert_to_wav_44100(input_path, output_path, add_silence=True):
    """
    转换音频为WAV格式，44.1kHz采样率，单声道
    """
    try:
        temp_path = input_path.parent / "temp_converted.wav"

        cmd = [
            'ffmpeg', '-y', '-i', str(input_path),
            '-ar', '44100',
            '-ac', '1',
            '-sample_fmt', 's16',
            str(temp_path)
        ]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore',
            timeout=60
        )

        if result.returncode != 0:
            print(f"FFmpeg转换警告: {result.stderr[:200] if result.stderr else '无错误输出'}")

        if add_silence and temp_path.exists():
            success = add_silence_to_audio(temp_path, output_path, silence_duration=0.5)
            temp_path.unlink(missing_ok=True)
            return success
        elif temp_path.exists():
            import shutil
            shutil.move(temp_path, output_path)
            return True
        else:
            import shutil
            shutil.copy(input_path, output_path)
            return True

    except FileNotFoundError:
        print("警告: 未找到ffmpeg，将使用原始音频文件")
        import shutil
        shutil.copy(input_path, output_path)
        return True
    except Exception as e:
        print(f"音频转换失败: {e}")
        import shutil
        shutil.copy(input_path, output_path)
        return True


def process_voices(voices, audio_dir, output_path, headers, download_audio_flag=True, convert_audio=True, add_silence=True):
    """
    处理语音数据（下载音频并生成训练数据）

    Args:
        voices: 语音数据列表
        audio_dir: 音频输出目录
        output_path: 输出根目录
        headers: 请求头
        download_audio_flag: 是否下载音频
        convert_audio: 是否转换音频格式
        add_silence: 是否添加静音

    Returns:
        list: 训练数据列表（无情绪标注）
    """
    training_data = []

    # 处理空列表的情况
    if not voices:
        return []

    # 根据第一个元素获取语言信息（假设所有元素语言相同）
    sample_lang = voices[0].get('language', 'unknown')
    desc = f"处理{sample_lang}语音（共{len(voices)}条）"

    for idx, voice in enumerate(tqdm(voices, desc=desc)):
        role_id = voice.get('role_id', 'unknown')
        role_name = voice.get('role_name', 'unknown')
        language = voice.get('language', 'unknown')

        # 生成文件名：角色ID_语言_序号_标题
        safe_title = re.sub(r'[^\w\u4e00-\u9fff]', '_', voice['title'])
        audio_filename = f"{role_id}_{language}_{idx:03d}_{safe_title}.wav"
        audio_path = audio_dir / audio_filename

        # 下载音频
        if download_audio_flag:
            temp_ogg_path = audio_dir / f"temp_{role_id}_{language}_{idx:03d}_{safe_title}.ogg"

            if download_audio(voice['audio_url'], temp_ogg_path, headers):
                if convert_audio:
                    if convert_to_wav_44100(temp_ogg_path, audio_path, add_silence=add_silence):
                        temp_ogg_path.unlink(missing_ok=True)
                    else:
                        audio_path = temp_ogg_path
                else:
                    temp_ogg_path.rename(audio_path)
            else:
                print(f"跳过: {voice['title']}")
                continue

        # 添加到训练数据（无情绪标注）
        training_data.append({
            'audio_path': str(audio_path.relative_to(output_path)),
            'text': voice['text'],
            'emotion': '',  # 空字符串表示无情绪标注
            'category': voice['category'],
            'title': voice['title'],
            'role_id': role_id,
            'role_name': role_name,
            'language': language
        })

    return training_data


def process_multiple_roles(role_ids, output_dir="ba_voices", download_audio_flag=True, convert_audio=True, add_silence=True):
    """
    处理多个角色的语音数据（日文和中文）

    Args:
        role_ids: 角色ID列表
        output_dir: 输出目录
        download_audio_flag: 是否下载音频
        convert_audio: 是否转换音频格式
        add_silence: 是否添加静音

    Returns:
        dict: 处理结果
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }

    # 创建输出目录
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)

    audio_dir = output_path / "audio"
    audio_dir.mkdir(exist_ok=True)

    all_jp_voices = []
    all_cn_voices = []
    processed_roles = []

    # 获取所有角色的语音数据
    for role_id in role_ids:
        print(f"\n{'='*60}")
        print(f"处理角色ID: {role_id}")
        print(f"{'='*60}")

        role_name, jp_voices, cn_voices = get_role_voices(role_id)

        if not role_name:
            print(f"未找到角色数据: {role_id}")
            continue

        print(f"角色名称: {role_name}")
        print(f"日配语音: {len(jp_voices)} 条")
        print(f"中配语音: {len(cn_voices)} 条")

        all_jp_voices.extend(jp_voices)
        all_cn_voices.extend(cn_voices)
        processed_roles.append({'id': role_id, 'name': role_name})

    if not all_jp_voices and not all_cn_voices:
        return {'success': False, 'message': '未找到任何语音数据'}

    # 合并所有语音
    all_voices = all_jp_voices + all_cn_voices

    print(f"\n{'='*60}")
    print(f"总计:")
    print(f"  日配语音: {len(all_jp_voices)} 条")
    print(f"  中配语音: {len(all_cn_voices)} 条")
    print(f"  合计: {len(all_voices)} 条")
    print(f"{'='*60}")

    # 分别处理日文和中文语音
    jp_data = process_voices(
        all_jp_voices, audio_dir, output_path, headers,
        download_audio_flag=download_audio_flag,
        convert_audio=convert_audio,
        add_silence=add_silence
    )

    cn_data = process_voices(
        all_cn_voices, audio_dir, output_path, headers,
        download_audio_flag=download_audio_flag,
        convert_audio=convert_audio,
        add_silence=add_silence
    )

    # 合并结果
    training_data = jp_data + cn_data

    # 保存训练数据 - JSON格式
    json_path = output_path / "training_data.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(training_data, f, ensure_ascii=False, indent=2)

    # 保存训练数据 - TXT格式 (fishspeech格式: audio_path|emotion|text)
    txt_path = output_path / "training_data.txt"
    with open(txt_path, 'w', encoding='utf-8') as f:
        for item in training_data:
            f.write(f"{item['audio_path']}|{item['emotion']}|{item['text']}\n")

    # 保存元数据
    metadata = {
        'roles': processed_roles,
        'total_voices': len(all_voices),
        'jp_voices': len(all_jp_voices),
        'cn_voices': len(all_cn_voices)
    }
    metadata_path = output_path / "metadata.json"
    with open(metadata_path, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*60}")
    print(f"处理完成!")
    print(f"  - 处理角色: {len(processed_roles)} 个")
    print(f"  - 日配语音: {len(all_jp_voices)} 条")
    print(f"  - 中配语音: {len(all_cn_voices)} 条")
    print(f"  - 训练数据: {txt_path}")
    print(f"  - 输出目录: {output_path}")
    print(f"{'='*60}")

    return {
        'success': True,
        'roles': processed_roles,
        'total_voices': len(all_voices),
        'jp_voices': len(all_jp_voices),
        'cn_voices': len(all_cn_voices),
        'output_dir': str(output_path),
        'training_data': training_data
    }


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description='GameKee碧蓝档案WIKI角色语音爬取工具 V4 - 支持多角色和日/中双语',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python ba_voice_crawler.py --roles 90627              # 下载单个角色
  python ba_voice_crawler.py --roles 90627 59934 67658  # 下载多个角色
  python ba_voice_crawler.py --roles 90627 --no-silence # 不添加静音

training_data格式:
  - training_data.txt: 训练数据文本格式
    格式: audio_path|emotion|text
    示例: audio/90627_jp_000_标题.wav||ブルーアーカイブ。
    注意: emotion字段为空，需要手动标注

音频文件名格式:
  {角色ID}_{语言}_{序号}_{标题}.wav
  示例: 90627_jp_000_标题.wav, 90627_cn_000_标题.wav
        """
    )

    parser.add_argument('--roles', '-r', nargs='+', type=int, help='角色ID列表（可输入多个）')
    parser.add_argument('--output', '-o', type=str, default='ba_voices', help='输出目录 (默认: ba_voices)')
    parser.add_argument('--no-download', action='store_true', help='不下载音频，只获取文本')
    parser.add_argument('--no-convert', action='store_true', help='不转换音频格式（保持ogg）')
    parser.add_argument('--no-silence', action='store_true', help='不在音频前后添加静音')

    args = parser.parse_args()

    # 处理角色列表
    if args.roles:
        print(f"\n将要下载 {len(args.roles)} 个角色的语音数据")

        # 处理所有角色
        result = process_multiple_roles(
            role_ids=args.roles,
            output_dir=args.output,
            download_audio_flag=not args.no_download,
            convert_audio=not args.no_convert,
            add_silence=not args.no_silence
        )

        if result['success']:
            print(f"\n✓ 成功处理 {len(result['roles'])} 个角色")
            print(f"  日配: {result['jp_voices']} 条")
            print(f"  中配: {result['cn_voices']} 条")
        else:
            print(f"\n✗ 处理失败: {result['message']}")
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
