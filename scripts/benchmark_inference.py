"""Benchmark a real registered checkpoint. No historical training metrics are reused."""
import argparse
import csv
import json
import platform
import statistics
import time
import psutil
from pathlib import Path


def main() -> None:
    parser=argparse.ArgumentParser()
    parser.add_argument("--model-id",default="published-vit5-v2.3")
    parser.add_argument("--samples",type=int,default=5)
    parser.add_argument("--warmup",type=int,default=1)
    parser.add_argument("--output-dir",type=Path,default=Path("benchmark-results"))
    parser.add_argument("--device",choices=["auto","cpu","cuda"],default="auto")
    parser.add_argument("--batch-size",type=int,default=1)
    parser.add_argument("--input-text",action="append",default=[])
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    registry=json.loads((root/"data/models.json").read_text(encoding="utf-8"))["models"]
    meta=next((m for m in registry if m["id"]==args.model_id),None)
    if not meta or not meta.get("live_inference_enabled"):
        raise SystemExit("Model is not enabled in the allowlisted registry")
    import torch
    import transformers
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    device="cuda" if args.device=="auto" and torch.cuda.is_available() else args.device
    if device=="auto": device="cpu"
    if device=="cuda" and not torch.cuda.is_available(): raise SystemExit("CUDA requested but unavailable")
    t0=time.perf_counter(); tokenizer=AutoTokenizer.from_pretrained(meta["repo_id"]); model=AutoModelForSeq2SeqLM.from_pretrained(meta["repo_id"]); model.to(device); model.eval(); load_ms=(time.perf_counter()-t0)*1000
    if args.samples < 1 or args.batch_size < 1 or args.warmup < 0: raise SystemExit("samples/batch-size must be positive and warmup must be non-negative")
    text=args.input_text or ["Tôi đang học xử lý ngôn ngữ tự nhiên."]
    texts=[text[i%len(text)] for i in range(args.batch_size)]
    input_lengths=[len(tokenizer(f"{meta.get('task_prefix','')}{t}")["input_ids"]) for t in texts]
    if max(input_lengths)>int(meta.get("max_source_tokens",64)): raise SystemExit("Input sample exceeds the model token limit")
    tokenized=tokenizer([f"{meta.get('task_prefix','')}{t}" for t in texts],padding=True,return_tensors="pt").to(device)
    if device=="cuda": torch.cuda.reset_peak_memory_stats()
    peak_process_memory=0
    def generate_batch():
        nonlocal peak_process_memory
        if device=="cuda": torch.cuda.synchronize()
        started=time.perf_counter()
        with torch.inference_mode(): generated=model.generate(**tokenized,num_beams=4,max_new_tokens=64)
        if device=="cuda": torch.cuda.synchronize()
        elapsed=(time.perf_counter()-started)*1000
        peak_process_memory=max(peak_process_memory,psutil.Process().memory_info().rss)
        tokens=sum(sum(token_id!=tokenizer.pad_token_id for token_id in sequence) for sequence in generated.tolist())
        return elapsed,tokens
    cold_batch_ms,cold_output_tokens=generate_batch()
    for _ in range(args.warmup): generate_batch()
    durations=[]; batch_durations=[]; output_lengths=[]
    for _ in range(args.samples):
        batch_ms,token_count=generate_batch()
        batch_durations.append(batch_ms)
        durations.append(batch_ms/args.batch_size)
        output_lengths.append(token_count)
    ordered=sorted(durations)
    result={"model_id":args.model_id,"repo_id":meta["repo_id"],"revision":meta.get("revision") or "main","task_prefix":meta.get("task_prefix",""),"device":device,"python":platform.python_version(),"torch":torch.__version__,"transformers":transformers.__version__,"hardware":platform.platform(),"input_texts":texts,"input_token_lengths":input_lengths,"generation":{"num_beams":4,"max_new_tokens":64},"batch_size":args.batch_size,"warmup_iterations":args.warmup,"measured_iterations":len(durations),"measured_samples":len(durations)*args.batch_size,"model_load_ms":load_ms,"cold_start_latency_ms":load_ms+cold_batch_ms,"cold_output_tokens":cold_output_tokens,"mean_latency_ms":statistics.mean(durations),"p50_latency_ms":ordered[int(.50*(len(ordered)-1))],"p95_latency_ms":ordered[int(.95*(len(ordered)-1))],"throughput_requests_per_second":(len(durations)*args.batch_size*1000)/sum(batch_durations),"output_tokens_per_second":sum(output_lengths)/(sum(batch_durations)/1000),"peak_process_memory_mb":round(peak_process_memory/1048576,2),"peak_gpu_memory_mb":torch.cuda.max_memory_allocated()/1048576 if device=="cuda" else None}
    args.output_dir.mkdir(parents=True,exist_ok=True)
    (args.output_dir/"benchmark.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    with (args.output_dir/"benchmark.csv").open("w",newline="",encoding="utf-8") as f: writer=csv.DictWriter(f,fieldnames=result);writer.writeheader();writer.writerow(result)
    print(json.dumps(result,indent=2))


if __name__=="__main__": main()
