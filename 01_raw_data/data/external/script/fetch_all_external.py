"""
外部API/スクレイピング 統合フェッチャー
======================================
全プラットフォームのAPI/スクレイピングを一括実行し、
CSVファイルを `data/` フォルダに吐き出す。

使用方法:
  # 個別に実行する場合:
  python fetch_google_places.py
  python fetch_tabelog.py
  python fetch_retty.py
  python fetch_instagram.py

  # 一括実行する場合:
  python fetch_all_external.py

注意事項:
  - 各スクリプトのREADMEとapi_config.env設定を確認してください
  - スクレイピング系(tabelog/retty)はrobots.txtを確認し、
    過度な負荷をかけないよう間隔を開けてください
  - APIキーはapi_config.envに記載し、絶対にgit commitしないでください
"""

import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
REPORT = []


def run(name: str, script: str) -> bool:
    print(f"\n{'='*60}")
    print(f"  {name}")
    print('='*60)
    try:
        result = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / script)],
            capture_output=True, text=True, timeout=300,
            cwd=str(SCRIPT_DIR),
        )
        print(result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr[:500])
        ok = result.returncode == 0
        REPORT.append((name, "OK" if ok else "FAILED"))
        return ok
    except subprocess.TimeoutExpired:
        print(f"  TIMEOUT (>5min)")
        REPORT.append((name, "TIMEOUT"))
        return False
    except Exception as e:
        print(f"  Error: {e}")
        REPORT.append((name, f"ERROR: {e}"))
        return False


def main():
    print("\n" + "="*60)
    print("  外部API 統合フェッチャー")
    print("  cafe 砂古 本店 M&A分析")
    print("="*60)

    scripts = [
        ("Google Places API",  "fetch_google_places.py"),
        ("Tabelog スクレイピング", "fetch_tabelog.py"),
        ("Retty スクレイピング",   "fetch_retty.py"),
        ("Instagram Graph API",  "fetch_instagram.py"),
    ]

    for name, script in scripts:
        run(name, script)

    # ── サマリー ────────────────────────────────────────────────
    print("\n" + "="*60)
    print("  実行結果サマリー")
    print("="*60)
    for name, status in REPORT:
        icon = "✓" if status == "OK" else "✗"
        print(f"  {icon} {name:<30} {status}")

    ok_count = sum(1 for _, s in REPORT if s == "OK")
    print(f"\n  成功: {ok_count}/{len(REPORT)}")

    if ok_count < len(REPORT):
        failed = [n for n, s in REPORT if s != "OK"]
        print(f"\n  失敗: {', '.join(failed)}")
        print("  各スクリプトのエラーメッセージを確認し、")
        print("  api_config.envにAPIキーを設定してから再実行してください。")
    else:
        print("\n  全スクリプトが正常に完了しました。")
        print("  data/フォルダのCSVファイルを更新済みです。")
        print("  build_db.pyを実行してDWHを更新してください:")

        db_dir = SCRIPT_DIR.parent / "02_transform_and_build"
        if db_dir.exists():
            print(f"    cd {db_dir.name} && python build_db.py")


if __name__ == "__main__":
    main()
