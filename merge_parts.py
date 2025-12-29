import os
from collections import defaultdict

def merge_parts(input_dir):
    # 找出所有分卷檔案
    parts = [f for f in os.listdir(input_dir) if ".part" in f]
    if not parts:
        print("⚠️ 沒有找到分卷檔案")
        return

    # 分組：依照原始檔名分組
    groups = defaultdict(list)
    for f in parts:
        base = f.split(".part")[0]
        groups[base].append(f)

    # 逐組檢查與合併
    for base, group_parts in groups.items():
        group_parts.sort()
        expected_parts = []
        i = 1
        while True:
            expected_name = f"{base}.part{i}"
            if expected_name in group_parts:
                expected_parts.append(expected_name)
                i += 1
            else:
                break

        if len(expected_parts) != len(group_parts):
            print(f"⚠️ 分卷不完整：{base}")
            print(f"找到的分卷：{group_parts}")
            print(f"預期的分卷：{expected_parts}")
            continue

        output_path = os.path.join(input_dir, os.path.basename(base))
        print(f"找到完整分卷：{group_parts}")
        with open(output_path, "wb") as outfile:
            for idx, part in enumerate(expected_parts, start=1):
                part_path = os.path.join(input_dir, part)
                print(f"合併進度：{idx}/{len(expected_parts)} ({int(idx/len(expected_parts)*100)}%) - {part_path}")
                with open(part_path, "rb") as pf:
                    outfile.write(pf.read())

        print(f"✅ 合併完成，輸出檔案：{output_path}")

        # 合併成功後刪除分卷
        for part in expected_parts:
            try:
                os.remove(os.path.join(input_dir, part))
                print(f"已刪除分卷：{part}")
            except Exception as e:
                print(f"刪除失敗 {part}: {e}")

if __name__ == "__main__":
    input_dir = r"D:\split"
    merge_parts(input_dir)
