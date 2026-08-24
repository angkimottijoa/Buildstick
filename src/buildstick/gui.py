"""A small Tkinter desktop app around :func:`buildstick.converter.convert`.

Run with:
    python3 -m buildstick.gui
or, after ``pip install -e .``:
    buildstick-gui

Tkinter ships with the Python standard library on Windows/macOS installers
and on most Linux distributions' "full" Python package (on some minimal
Linux installs you may need to separately install a package such as
``python3-tk``). No other dependency is required.
"""
from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
import traceback
from tkinter import filedialog, messagebox, ttk

from .converter import convert


class BuildstickApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Buildstick - 스키매틱 -> Bedrock 구조물 변환기")
        root.geometry("720x560")
        root.minsize(640, 480)

        self._queue: "queue.Queue[tuple[str, str]]" = queue.Queue()
        self._worker: threading.Thread | None = None

        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.overrides_path = tk.StringVar()
        self.split_enabled = tk.BooleanVar(value=False)
        self.tile_size = tk.StringVar(value="64")
        self.hollow_enabled = tk.BooleanVar(value=False)
        self.wall_thickness = tk.StringVar(value="1")

        self._build_widgets()
        self.root.after(100, self._drain_queue)

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _build_widgets(self):
        pad = {"padx": 8, "pady": 6}

        input_frame = ttk.LabelFrame(self.root, text="1. 입력 스키매틱 (.schem / .schematic)")
        input_frame.pack(fill="x", **pad)
        entry = ttk.Entry(input_frame, textvariable=self.input_path)
        entry.pack(side="left", fill="x", expand=True, padx=(8, 4), pady=8)
        ttk.Button(input_frame, text="찾아보기...", command=self._pick_input).pack(side="left", padx=(0, 8), pady=8)

        hollow_frame = ttk.LabelFrame(self.root, text="2. (선택) 속이 꽉 찬 구조물 비우기")
        hollow_frame.pack(fill="x", **pad)
        ttk.Checkbutton(
            hollow_frame,
            text="내부를 비우고 겉껍데기만 남기기 (표면은 그대로, 완전히 둘러싸인 내부만 제거)",
            variable=self.hollow_enabled,
            command=self._on_hollow_toggle,
        ).pack(anchor="w", padx=8, pady=(8, 0))

        thickness_row = ttk.Frame(hollow_frame)
        thickness_row.pack(fill="x", padx=8, pady=(2, 8))
        ttk.Label(thickness_row, text="벽 두께 (블록):").pack(side="left")
        self.wall_thickness_entry = ttk.Entry(thickness_row, textvariable=self.wall_thickness, width=6)
        self.wall_thickness_entry.pack(side="left", padx=(6, 0))
        ttk.Label(
            thickness_row,
            text="(표면에서 이 두께만큼은 항상 그대로 남아 구멍이 생기지 않습니다)",
            foreground="#666666",
        ).pack(side="left", padx=(8, 0))
        self._set_wall_thickness_enabled(False)

        split_frame = ttk.LabelFrame(self.root, text="3. 출력 방식")
        split_frame.pack(fill="x", **pad)
        ttk.Checkbutton(
            split_frame,
            text="큰 구조물을 조각내서 설치용 팩으로 만들기 (function + Structure Block 설치용 포함)",
            variable=self.split_enabled,
            command=self._on_split_toggle,
        ).pack(anchor="w", padx=8, pady=(8, 0))

        tile_row = ttk.Frame(split_frame)
        tile_row.pack(fill="x", padx=8, pady=(2, 8))
        ttk.Label(tile_row, text="조각 최대 크기 (블록, 한 변):").pack(side="left")
        self.tile_size_entry = ttk.Entry(tile_row, textvariable=self.tile_size, width=6)
        self.tile_size_entry.pack(side="left", padx=(6, 0))
        ttk.Label(
            tile_row,
            text="(구조물 블록으로 직접 설치하려면 64 이하 권장)",
            foreground="#666666",
        ).pack(side="left", padx=(8, 0))
        self._set_tile_size_enabled(False)

        output_frame = ttk.LabelFrame(self.root, text="4. 출력 위치")
        output_frame.pack(fill="x", **pad)
        self.output_entry = ttk.Entry(output_frame, textvariable=self.output_path)
        self.output_entry.pack(side="left", fill="x", expand=True, padx=(8, 4), pady=8)
        self.output_button = ttk.Button(output_frame, text="찾아보기...", command=self._pick_output)
        self.output_button.pack(side="left", padx=(0, 8), pady=8)

        overrides_frame = ttk.LabelFrame(self.root, text="5. (선택) 블록 매핑 오버라이드 JSON")
        overrides_frame.pack(fill="x", **pad)
        ttk.Entry(overrides_frame, textvariable=self.overrides_path).pack(
            side="left", fill="x", expand=True, padx=(8, 4), pady=8
        )
        ttk.Button(overrides_frame, text="찾아보기...", command=self._pick_overrides).pack(
            side="left", padx=(0, 4), pady=8
        )
        ttk.Button(overrides_frame, text="지우기", command=lambda: self.overrides_path.set("")).pack(
            side="left", padx=(0, 8), pady=8
        )

        action_frame = ttk.Frame(self.root)
        action_frame.pack(fill="x", **pad)
        self.convert_button = ttk.Button(action_frame, text="변환하기", command=self._start_convert)
        self.convert_button.pack(side="left")
        self.progress = ttk.Progressbar(action_frame, mode="indeterminate")
        self.progress.pack(side="left", fill="x", expand=True, padx=(12, 0))

        log_frame = ttk.LabelFrame(self.root, text="로그")
        log_frame.pack(fill="both", expand=True, **pad)
        self.log_text = tk.Text(log_frame, wrap="word", state="disabled")
        scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        scrollbar.pack(side="left", fill="y", pady=8, padx=(0, 8))

    # ------------------------------------------------------------------
    # File pickers
    # ------------------------------------------------------------------
    def _pick_input(self):
        path = filedialog.askopenfilename(
            title="스키매틱 선택",
            filetypes=[("Schematic files", "*.schem *.schematic"), ("All files", "*.*")],
        )
        if not path:
            return
        self.input_path.set(path)
        if not self.output_path.get():
            base, _ = os.path.splitext(path)
            self.output_path.set(base + (".pack" if self.split_enabled.get() else ".mcstructure"))

    def _pick_output(self):
        if self.split_enabled.get():
            path = filedialog.askdirectory(title="설치용 팩을 만들 폴더 선택")
        else:
            path = filedialog.asksaveasfilename(
                title="저장할 .mcstructure 파일",
                defaultextension=".mcstructure",
                filetypes=[("Bedrock structure", "*.mcstructure"), ("All files", "*.*")],
            )
        if path:
            self.output_path.set(path)

    def _pick_overrides(self):
        path = filedialog.askopenfilename(
            title="오버라이드 JSON 선택", filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if path:
            self.overrides_path.set(path)

    def _on_split_toggle(self):
        self._set_tile_size_enabled(self.split_enabled.get())

    def _set_tile_size_enabled(self, enabled: bool):
        self.tile_size_entry.configure(state="normal" if enabled else "disabled")

    def _on_hollow_toggle(self):
        self._set_wall_thickness_enabled(self.hollow_enabled.get())

    def _set_wall_thickness_enabled(self, enabled: bool):
        self.wall_thickness_entry.configure(state="normal" if enabled else "disabled")

    # ------------------------------------------------------------------
    # Logging helpers (safe to call from the worker thread)
    # ------------------------------------------------------------------
    def _log(self, message: str):
        self._queue.put(("log", message))

    def _drain_queue(self):
        try:
            while True:
                kind, payload = self._queue.get_nowait()
                if kind == "log":
                    self.log_text.configure(state="normal")
                    self.log_text.insert("end", payload + "\n")
                    self.log_text.see("end")
                    self.log_text.configure(state="disabled")
                elif kind == "done":
                    self._on_worker_done(success=True, message=payload)
                elif kind == "error":
                    self._on_worker_done(success=False, message=payload)
        except queue.Empty:
            pass
        self.root.after(100, self._drain_queue)

    # ------------------------------------------------------------------
    # Conversion
    # ------------------------------------------------------------------
    def _start_convert(self):
        if self._worker is not None and self._worker.is_alive():
            return

        input_path = self.input_path.get().strip()
        output_path = self.output_path.get().strip()
        overrides_path = self.overrides_path.get().strip() or None

        if not input_path:
            messagebox.showerror("입력 필요", "먼저 스키매틱 파일을 선택하세요.")
            return
        if not output_path:
            messagebox.showerror("출력 필요", "출력 위치를 선택하세요.")
            return

        tile_size = None
        if self.split_enabled.get():
            try:
                tile_size = int(self.tile_size.get())
                if tile_size <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("잘못된 값", "조각 크기는 1 이상의 정수여야 합니다.")
                return

        wall_thickness = 1
        if self.hollow_enabled.get():
            try:
                wall_thickness = int(self.wall_thickness.get())
                if wall_thickness <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("잘못된 값", "벽 두께는 1 이상의 정수여야 합니다.")
                return

        self.convert_button.configure(state="disabled")
        self.progress.start(12)
        self._log(f"변환 시작: {input_path}")

        self._worker = threading.Thread(
            target=self._run_conversion,
            args=(input_path, output_path, overrides_path, tile_size, self.hollow_enabled.get(), wall_thickness),
            daemon=True,
        )
        self._worker.start()

    def _run_conversion(self, input_path, output_path, overrides_path, tile_size, hollow_walls, wall_thickness):
        try:
            result = convert(
                input_path,
                output_path,
                overrides_path=overrides_path,
                split_tile_size=tile_size,
                hollow_walls=hollow_walls,
                wall_thickness=wall_thickness,
            )
            grid = result.grid
            lines = [
                f"입력: {grid.width}x{grid.height}x{grid.length} ({grid.volume()} blocks, {grid.source_format})",
            ]
            if hollow_walls:
                lines.append(f"내부 비우기: {result.hollowed_count}개 블록 제거 (벽 두께 {wall_thickness})")
            if result.split is None:
                lines.append(f"출력 완료: {output_path}")
            else:
                split_result = result.split
                lines.append(f"설치용 팩 완료: {split_result.pack_dir}")
                lines.append(f"  조각 수: {len(split_result.tiles)}")
                lines.append(f"  자동 조립 함수: {split_result.function_path}")
                lines.append(f"    게임 내 실행: /function {split_result.base_name}/build")
                lines.append(f"  구조물 블록 설치용(베스트 에포트): {split_result.structure_block_installer_path}")
                lines.append(f"  설정 안내 텍스트: {split_result.setup_notes_path}")
            lines.append("")
            lines.append("블록 매핑 요약:")
            lines.append(result.mapper.summary())
            self._queue.put(("done", "\n".join(lines)))
        except Exception:  # noqa: BLE001 - surface any failure in the UI, not just the console
            self._queue.put(("error", traceback.format_exc()))

    def _on_worker_done(self, success: bool, message: str):
        self.progress.stop()
        self.convert_button.configure(state="normal")
        self._log(message)
        if success:
            messagebox.showinfo("완료", "변환이 완료되었습니다. 로그를 확인하세요.")
        else:
            messagebox.showerror("오류", "변환 중 오류가 발생했습니다. 로그를 확인하세요.")


def main():
    root = tk.Tk()
    BuildstickApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
