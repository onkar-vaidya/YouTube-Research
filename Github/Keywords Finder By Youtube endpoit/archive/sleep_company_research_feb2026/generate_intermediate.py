
import shutil
import importlib.util
import sys
import os

def main():
    print("📸 Creating snapshot of current log...")
    # 1. Snapshot JSON
    if os.path.exists("youtube_search_full_log.json"):
        shutil.copy("youtube_search_full_log.json", "temp_log.json")
    else:
        print("❌ No log file found!")
        return

    try:
        # 2. Run consolidated report generation
        print("📊 Generating intermediate CSV...")
        spec = importlib.util.spec_from_file_location("gen_consol", "generate_consolidated_report.py")
        gen_consol = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gen_consol)

        # Patch & Run
        gen_consol.INPUT_JSON = "temp_log.json"
        gen_consol.OUTPUT_CSV = "temp_consolidated.csv"
        gen_consol.main()

        # 3. Run Excel report generation
        print("📈 Generating intermediate Excel...")
        spec2 = importlib.util.spec_from_file_location("gen_excel", "generate_excel_report.py")
        gen_excel = importlib.util.module_from_spec(spec2)
        spec2.loader.exec_module(gen_excel)

        # Patch & Run
        gen_excel.INPUT_JSON = "temp_log.json"
        gen_excel.INPUT_CSV = "temp_consolidated.csv"
        gen_excel.OUTPUT_XLSX = "Intermediate_Sleep_Company_Report.xlsx"
        gen_excel.main()

        print("✅ Intermediate report generated: Intermediate_Sleep_Company_Report.xlsx")
        
    except Exception as e:
        print(f"❌ Error generating report: {e}")
        import traceback
        traceback.print_exc()

    finally:
        # Cleanup
        if os.path.exists("temp_log.json"):
            os.remove("temp_log.json")
        if os.path.exists("temp_consolidated.csv"):
            os.remove("temp_consolidated.csv")

if __name__ == "__main__":
    main()
