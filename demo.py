"""架空の検索機能を題材に、開発区間をメモリ内で再現する。外部接続は不要。"""
from job_controller import assess, Handoff, Record, Stop, prepare_end, start, verify_end


def demo(conflict=False):
    """通常時は次の再開点を表示し、競合時は保存前に停止する。"""
    record = Record("doc-1", Handoff("rev-1", (), ("検索結果の並び順",), "並び順を確認"))
    opened = start(record, "rev-1")
    print("READY", opened.handoff.next_step)

    # 作業中に別の人が正本を更新した場合を再現する。
    if conflict:
        record = Record("doc-2", Handoff("rev-1", (), ("検索条件",), "検索条件を確認"))
    proposal = Handoff("rev-2", ("検索結果の並び順",), ("空の検索結果",), "0件の表示を確認")
    plan = prepare_end(opened, record, "rev-2", proposal, reviewed=True)
    print("PREPARED")

    # 模擬保存。実環境では保存先が旧版照合と更新を一つの操作で行う。
    if record.version != plan.version:
        raise Stop("RECORD_CHANGED")
    record = Record("doc-3", plan.handoff)
    print(verify_end(plan, "doc-3", record, "rev-2"))
    print("READY", start(record, "rev-2").handoff.next_step)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("command", nargs="?", help="開始sync / 再開sync / 終了sync の判定例")
    parser.add_argument("--conflict", action="store_true", help="正本の競合を再現")
    try:
        args = parser.parse_args()
        if args.command is None:
            demo(args.conflict)
        elif args.conflict:
            parser.error("--conflict は通常デモ専用です")
        else:
            print("DEMO", assess(args.command, ()))
    except Stop as error:
        print("STOP", error)
        raise SystemExit(1)
