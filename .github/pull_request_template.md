## 改了什么

<!-- 一句话结论；再列关键文件 -->

## 为什么

<!-- 对应 issue / 现场证据；没有证据就写「未验证」 -->

## 验证

- [ ] `python -m unittest discover -s tests` → OK
- [ ] `python scripts/check.py` → `FAIL 0`
- [ ] `ruff check .` → 无报错（装了 ruff 才跑）
- [ ] 改了 doctor 判定：先补红样本，再让绿通过
- [ ] 版本三联（`VERSION` / `package.json` / `SKILL.md`）一致；`CHANGELOG.md` 已记

## 边界

- [ ] 没碰 `tools/`、`runs/`、`.pi/`
- [ ] 没有密钥、真实名单、本机绝对路径进入 diff
- [ ] 没改 `lab/` 历史证据（新实验另开目录）

## 备注

<!-- 未验证项、风险、回滚方式 -->
