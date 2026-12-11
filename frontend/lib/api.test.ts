import {describe,expect,it} from "vitest";
import registry from "../../data/experiments.json";

describe("offline experiment registry",()=>{
  it("contains the six required configurations",()=>{
    expect(registry.experiments).toHaveLength(6);
    expect(registry.experiments.map(x=>x.id)).toContain("vit5-400k-synthetic-dpo");
  });
  it("does not publish unresolved DPO metrics",()=>{
    const dpo=registry.experiments.filter(x=>x.training_method==="sft+dpo");
    expect(dpo.every(x=>x.evaluation.bleu===null)).toBe(true);
  });
});
