from __future__ import annotations

import argparse
from pathlib import Path

import pythoncom
import win32com.client


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input_docx")
    parser.add_argument("output_pdf")
    args = parser.parse_args()
    src = Path(args.input_docx).resolve()
    dst = Path(args.output_pdf).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)

    pythoncom.CoInitialize()
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    word.ScreenUpdating = False
    try:
        word.Options.CheckSpellingAsYouType = False
        word.Options.CheckGrammarAsYouType = False
        doc = word.Documents.Open(
            str(src),
            ConfirmConversions=False,
            ReadOnly=True,
            AddToRecentFiles=False,
            Visible=False,
            OpenAndRepair=False,
        )
        try:
            doc.ExportAsFixedFormat(
                str(dst),
                17,
                False,
                1,
                0,
                1,
                1,
                0,
                True,
                True,
                0,
                True,
                True,
                False,
            )
            pages = doc.ComputeStatistics(2)
        finally:
            doc.Close(False)
        print(f"PDF={dst}; pages={pages}")
    finally:
        word.Quit()
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    main()
