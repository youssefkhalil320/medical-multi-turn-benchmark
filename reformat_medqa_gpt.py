# import pandas as pd
# import os
# import json
# from tqdm.auto import tqdm   
# import openai
# import argparse
# import re
# from dotenv import load_dotenv


# PROMPT_TEMPLATE = """You are an assistant that converts medical forum encounters into a single structured JSON object.
# Each encounter includes (a) the image/metadata block and (b) one or more forum responses. Extract clinical facts only from the given text; do not hallucinate.

# Here are the information that you need to extract and the format to follow:
# {OUTPUT_FORMAT}

# Conflict resolution:

# - If responses conflict, prefer: 
# Just pick of the answers and follow it according to the following criteria and priorities:
# (1) clinician-authored advice; 
# (2) The answer that gives clear symptom name, position, color and clear ground truth
# (3) the answer that is more rich and can fill more feilds in the answer

# Missing data:

# - For scalar fields (strings/numbers), use "NA" when missing.

# - For list fields, use an empty array [] when missing.

# Input format:
# - medical case description with MCQ question about the diagnosis
# - GPT answer to the question with explanation

# - Just return the JSON object; do not include any other text

# ok, here is the input:
# - The case: {MEDICAL_CASE}

# - The GPT answer: {GPT_ANSWER}
# """

# def build_full_prompt(template: str, output_format: dict, medical_question: str, gpt_answer: str) -> str:
#     return (
#         template
#         .replace("{OUTPUT_FORMAT}", json.dumps(output_format, indent=2))
#         .replace("{MEDICAL_CASE}", json.dumps(medical_question, indent=2))
#         .replace("{GPT_ANSWER}", json.dumps(gpt_answer, indent=2))
#     )

# def main():
#     parser = argparse.ArgumentParser()
#     parser.add_argument("--max-records", type=int, default=None,
#                         help="If set, only process the first N rows. If omitted, process all.")
#     parser.add_argument("--input_data", type=str, default="/home/youssef.mohamed/repos/medical-multi-turn-benchmark/UltraMedical/medqa_gpt.csv",
#                         help="structured output format.")
#     parser.add_argument("--output_format", type=str, default="/home/youssef.mohamed/repos/medical-multi-turn-benchmark/data_reformatting/structured_medical_record_template.json",
#                         help="structured output format.")
#     parser.add_argument("--model", type=str, default="gpt-4o",
#                         help="OpenAI model name.")
#     parser.add_argument("--temperature", type=float, default=0.4,
#                         help="Sampling temperature.")
#     parser.add_argument("--max-tokens", type=int, default=1500,
#                         help="Max tokens for the completion.")
#     parser.add_argument("--json-mode", action="store_true",
#                     help="Use response_format={'type':'json_object'} for stricter JSON.")
#     args = parser.parse_args()
#     # Load the original MedQA dataset
#     df = pd.read_csv(args.input_data)
#     output_format  = json.load(open(args.output_format, "r", encoding="utf-8"))

#     num_records = args.max_records if args.max_records is not None else len(df)

#     load_dotenv()
#     openai_api_key = os.getenv("OPENAI_API_KEY")
#     if not openai_api_key:
#         raise RuntimeError("OPENAI_API_KEY not set. Put it in your .env or shell environment.")
#     client = openai.OpenAI(api_key=openai_api_key)

#     for idx in range(num_records):
#         # Reformat the question
#         question_id = df.at[idx, 'id'] 
#         question = df.at[idx, 'question']
#         gpt_answer = df.at[idx, 'gpt_answer']

#         full_prompt = build_full_prompt(PROMPT_TEMPLATE, output_format, question, gpt_answer)

#         # Call the model
#         try:
#             response = client.chat.completions.create(
#                 model=args.model,
#                 messages=[{"role": "user", "content": full_prompt}],
#                 temperature=args.temperature,
#                 max_tokens=args.max_tokens,
#             )
#             raw_text = (response.choices[0].message.content or "").strip()
#             print(f"Record ID: {question_id}\nReformatted Output:\n{raw_text}\n{'-'*80}\n")
#         except Exception as e:
#             print(f"Error processing record ID {question_id}: {e}")

# if __name__ == "__main__":
#     main()

import pandas as pd
import os
import json
from tqdm.auto import tqdm
import openai
import argparse
import re
from dotenv import load_dotenv


PROMPT_TEMPLATE = """You are an assistant that converts medical forum encounters into a single structured JSON object.
Each encounter includes (a) the image/metadata block and (b) one or more forum responses. Extract clinical facts only from the given text; do not hallucinate.

Here are the information that you need to extract and the format to follow:
{OUTPUT_FORMAT}

Conflict resolution:

- If responses conflict, prefer: 
Just pick of the answers and follow it according to the following criteria and priorities:
(1) clinician-authored advice; 
(2) The answer that gives clear symptom name, position, color and clear ground truth
(3) the answer that is more rich and can fill more feilds in the answer

Missing data:

- For scalar fields (strings/numbers), use "NA" when missing.

- For list fields, use an empty array [] when missing.

Input format:
- medical case description with MCQ question about the diagnosis
- GPT answer to the question with explanation

- Just return the JSON object; do not include any other text

ok, here is the input:
- The case: {MEDICAL_CASE}

- The GPT answer: {GPT_ANSWER}
"""

def build_full_prompt(template: str, output_format: dict, medical_question: str, gpt_answer: str) -> str:
    return (
        template
        .replace("{OUTPUT_FORMAT}", json.dumps(output_format, indent=2))
        .replace("{MEDICAL_CASE}", json.dumps(medical_question, indent=2))
        .replace("{GPT_ANSWER}", json.dumps(gpt_answer, indent=2))
    )

def safe_parse_json(text: str):
    """
    Try to parse JSON; if the model returned extra text, extract the outermost {...}.
    Returns (obj, error_str_or_None).
    """
    try:
        return json.loads(text), None
    except Exception as e1:
        # try to extract the largest JSON object in the string
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            candidate = text[start:end+1]
            try:
                return json.loads(candidate), None
            except Exception as e2:
                return None, f"JSON decode failed (after extraction): {e2}"
        return None, f"JSON decode failed: {e1}"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-records", type=int, default=None,
                        help="If set, only process the first N rows. If omitted, process all.")
    parser.add_argument("--input_data", type=str, default="/home/youssef.mohamed/repos/medical-multi-turn-benchmark/UltraMedical/medqa_gpt.csv",
                        help="Path to the CSV input data.")
    parser.add_argument("--output_format", type=str, default="/home/youssef.mohamed/repos/medical-multi-turn-benchmark/data_reformatting/structured_medical_record_template.json",
                        help="Path to the structured output format template (JSON).")
    parser.add_argument("--output_json", type=str, default=None,
                        help="Path to write the aggregated JSON array output (e.g., out.json). If omitted, derives from input filename.")
    parser.add_argument("--model", type=str, default="gpt-4o",
                        help="OpenAI model name.")
    parser.add_argument("--temperature", type=float, default=0.4,
                        help="Sampling temperature.")
    parser.add_argument("--max-tokens", type=int, default=1500,
                        help="Max tokens for the completion.")
    parser.add_argument("--json-mode", action="store_true",
                        help="Use response_format={'type':'json_object'} for stricter JSON.")
    args = parser.parse_args()

    # Load data and template
    df = pd.read_csv(args.input_data)
    output_format  = json.load(open(args.output_format, "r", encoding="utf-8"))

    num_records = args.max_records if args.max_records is not None else len(df)

    # Output path
    out_path = args.output_json
    if not out_path:
        stem, _ = os.path.splitext(args.input_data)
        out_path = f"{stem}_reformatted.json"

    # OpenAI client
    load_dotenv()
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        raise RuntimeError("OPENAI_API_KEY not set. Put it in your .env or shell environment.")
    client = openai.OpenAI(api_key=openai_api_key)

    # Collect results to write as a single JSON array
    aggregated = []

    for idx in tqdm(range(num_records), desc="Processing records"):
        question_id = df.at[idx, 'id']
        question = df.at[idx, 'question']
        gpt_answer = df.at[idx, 'gpt_answer']

        full_prompt = build_full_prompt(PROMPT_TEMPLATE, output_format, question, gpt_answer)

        try:
            kwargs = dict(
                model=args.model,
                messages=[{"role": "user", "content": full_prompt}],
                temperature=args.temperature,
                max_tokens=args.max_tokens,
            )
            if args.json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            response = client.chat.completions.create(**kwargs)
            raw_text = (response.choices[0].message.content or "").strip()

            parsed, err = safe_parse_json(raw_text)
            if parsed is None:
                # keep failure info but still include raw_text for debugging
                aggregated.append({
                    "id": question_id,
                    "error": err,
                    "raw_text": raw_text
                })
            else:
                aggregated.append({
                    "id": question_id,
                    "record": parsed
                })

        except Exception as e:
            aggregated.append({
                "id": question_id,
                "error": f"API call failed: {e}"
            })

    # Save as a single JSON file (array of objects)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(aggregated, f, ensure_ascii=False, indent=2)

    print(f"Wrote {len(aggregated)} records to {out_path}")

if __name__ == "__main__":
    main()

"""
Example:
python reformat_medqa_gpt.py \
  --input_data /home/youssef.mohamed/repos/medical-multi-turn-benchmark/UltraMedical/medqa_gpt.csv \
  --output_format /home/youssef.mohamed/repos/medical-multi-turn-benchmark/data_reformatting/structured_medical_record_template.json \
  --model gpt-4o \
  --temperature 0.4 \
  --max-tokens 1500 \
  --max-records 100 \
  --json-mode \
  --output_json /home/youssef.mohamed/repos/medical-multi-turn-benchmark/UltraMedical/medqa_gpt_reformatted_100.json
"""


"""
python reformat_medqa_gpt.py --input_data /home/youssef.mohamed/repos/medical-multi-turn-benchmark/UltraMedical/medqa_gpt.csv \
    --output_format /home/youssef.mohamed/repos/medical-multi-turn-benchmark/data_reformatting/structured_medical_record_template.json \
    --model gpt-4o \
    --temperature 0.4 \
    --max-tokens 1500 \
    --max-records 1
"""