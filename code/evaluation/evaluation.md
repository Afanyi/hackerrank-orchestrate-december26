# Evaluation

Each scored case is checked from evidence to decision by `code/evaluation/main.py`, which re-derives funded metrics from the raw records (independently of the agent's allocation code) and reads the agent trace for that case.

- **Evidence:** every cited record exists and is dated on or before `as_of`; funded scopes and the request are cited.
- **Reasoning:** reported cost per outcome matches the records; `meets_limit` agrees with the value; the rationale names funded ads and does not explain leftover money that does not exist; proposed tests state what varies, what is held fixed and a decision rule, and their budget check is consistent.
- **Decision:** allocations + unallocated = budget; only eligible scopes and client ads; settled evidence; secondary limit met (re-derived); scope caps and ad limits respected.

Verdicts: **PASS** (no issue), **WARN** (valid plan, but a note: model output not used, injection-like text handled, or an uncited request or funded scope), **FAIL** (a hard check failed). Hard checks were calibrated so that all 37 published worked plans pass.

## Summary

- Cases: 500 (PASS: 500, WARN: 0, FAIL: 0)
- How rows were produced: agent: 343, deterministic: 157
- Output contract: OK

## Calibration on the 37 sample requests

The sample requests are not scored and are not in `output.csv`. They were run through the same agent (`code/evaluation/samples/`) and compared field by field with the published worked plans in `dataset/sample_output.csv`. The hard checks above were also run on the published worked plans themselves and calibrated until all 37 pass.

- Verdicts on the agent's sample plans: PASS: 37
- Allocations exact: 37/37
- Unallocated budget exact: 37/37
- Decision-metric rows matching value, status and limit check: 270/270
- Proposed test given where the worked plan has one: 7 given / 7 expected
- Creative recommendation given: 7 given / 7 expected

## Verdicts

| case_id | verdict | reason | steps |
|---|---|---|---|
| case_36 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_37 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_38 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_41 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_43 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_44 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_46 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_47 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_48 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_49 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_50 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_52 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_54 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_55 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_57 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_58 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_59 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_60 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_61 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_62 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_63 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_64 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_65 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_67 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_68 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_70 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_71 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s); withdrew 1 pair(s) |
| case_72 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_73 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_74 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_75 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 2 pair(s) |
| case_76 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_77 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_78 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_80 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_81 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_82 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_83 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_85 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_86 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_87 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_88 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_89 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_90 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_91 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_93 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s); withdrew 1 pair(s) |
| case_94 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_99 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_100 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_101 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_102 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_103 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_106 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_107 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_109 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_111 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_112 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_113 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_114 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_115 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_116 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_117 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_118 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_119 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_121 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_122 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_123 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_124 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_126 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_127 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s); withdrew 1 pair(s) |
| case_128 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_129 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_131 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_132 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_133 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_134 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_135 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_138 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_139 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_140 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_141 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_142 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_143 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_145 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_147 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_148 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_149 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_150 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_151 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_152 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_153 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_155 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_156 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_157 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_158 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_160 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_161 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_162 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_164 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_165 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_166 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_168 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_169 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_170 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_171 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_172 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_173 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_175 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_176 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_177 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_178 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_179 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_180 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_182 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_183 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_184 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_188 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_189 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_190 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_191 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_192 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_193 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_195 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_196 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_197 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_198 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_199 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_200 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_201 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_202 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_205 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_207 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_208 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_209 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_210 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_211 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_212 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_213 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_214 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_215 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_216 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_217 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_218 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_219 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_221 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_222 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_224 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_225 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_226 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_227 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_228 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_229 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_231 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_232 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_233 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_234 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_235 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_236 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 2 pair(s) |
| case_237 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s); withdrew 1 pair(s) |
| case_238 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_240 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_241 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_242 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_243 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_244 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_245 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_246 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s); withdrew 1 pair(s) |
| case_247 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_249 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_250 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_251 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_253 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_254 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_255 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_256 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_257 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_258 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_260 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_261 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_263 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_264 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_265 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_266 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_267 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_268 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s); withdrew 1 pair(s) |
| case_270 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_272 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_273 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_274 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_275 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_276 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_277 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_281 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_282 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_283 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_285 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_287 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_288 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_289 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_290 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_291 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_293 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_294 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_295 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_296 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_297 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_298 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_299 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_300 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_302 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_303 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_304 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_305 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_306 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_307 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_308 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_309 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_311 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_312 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_313 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_314 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_315 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_316 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_317 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_318 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_319 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_320 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_322 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_323 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_325 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_326 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_327 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_328 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_329 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_330 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_331 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_332 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_333 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_334 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_335 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_336 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_337 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_339 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_340 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_342 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_343 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_346 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_347 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_348 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_349 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_350 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_351 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_352 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_353 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_354 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_355 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_358 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_359 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_360 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_361 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_362 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_364 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_365 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_366 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_367 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_370 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_371 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_372 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_374 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_375 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_376 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_377 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_378 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_379 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_380 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_382 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_383 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_384 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_385 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_386 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_387 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_388 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_389 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_390 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_391 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_392 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_393 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_394 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_395 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_396 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_397 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s); withdrew 1 pair(s) |
| case_398 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_399 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_400 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_401 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_402 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_404 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_406 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_407 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_408 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_409 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s); withdrew 1 pair(s) |
| case_411 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_412 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_413 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_414 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_415 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_416 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_417 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_418 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_419 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_421 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_422 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_423 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_424 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_425 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_426 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_427 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_429 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_430 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_431 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_432 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_433 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_434 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_435 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_436 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_437 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_438 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_440 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_441 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_442 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_443 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_444 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_446 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_447 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_448 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_449 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_450 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_451 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_452 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_453 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_454 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_455 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_456 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_457 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_458 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_459 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_460 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_461 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_462 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_463 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_464 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_465 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_466 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_467 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_468 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_469 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_470 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_471 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_472 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_473 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_474 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_477 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_479 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_480 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_481 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_482 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_483 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_484 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_485 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_486 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_487 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_488 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_490 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_491 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_492 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_494 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_495 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_497 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_498 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_499 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_500 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_501 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_502 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_503 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_505 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_507 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_510 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_512 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_513 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_514 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_515 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_516 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_517 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_518 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_519 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_520 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_521 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_522 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_523 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_525 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_526 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_528 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_529 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_531 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_532 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_533 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_534 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_535 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_536 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_537 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_538 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_539 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_541 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_542 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_543 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_544 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_545 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_546 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_547 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_548 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_550 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_551 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_552 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_553 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_554 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_555 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_556 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_557 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_559 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_561 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_562 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_565 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_567 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_568 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_569 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_570 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_571 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_572 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_573 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_574 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_575 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_576 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_577 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_578 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_579 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_580 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_581 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_582 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_584 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_585 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_586 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_587 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_588 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_589 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_590 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_591 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_592 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_593 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_595 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_596 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_597 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_598 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_599 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_600 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_601 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_602 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_603 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_604 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_605 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_606 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_607 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_608 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_609 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_610 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_611 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_612 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_613 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_614 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s); withdrew 1 pair(s) |
| case_617 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_618 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_619 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_620 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_621 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_622 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_624 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_625 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s); withdrew 1 pair(s) |
| case_626 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_627 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_628 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_629 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_631 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_632 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_634 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_635 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_638 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_639 | PASS | evidence, reasoning and decision checks passed | agent; 2 model call(s), 1 repair(s) |
| case_640 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_641 | PASS | evidence, reasoning and decision checks passed | deterministic; 0 model call(s), 0 repair(s) |
| case_642 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
| case_643 | PASS | evidence, reasoning and decision checks passed | agent; 1 model call(s), 0 repair(s) |
