# Proof Tree Submission Format

Your proof tree must be submitted as a valid JSON file. The structure should mirror the logical structure of your derivation: each node represents the application of a typing rule and contains:

- rule: the name of the typing rule applied.
- judgement: the typing judgement established by that rule.
- premises: a list of premises required by the rule.

Leaf nodes should have an empty list of premises (`[]`). If a premise is an assumption from the typing environment (e.g., `Γ(x)=low`), it may be represented as a string in the premises list.

## Required Structure

{
  "proof_tree": {
    "rule": "<rule-name>",
    "judgement": "<typing judgement>",
    "premises": [
      {
        "rule": "...",
        "judgement": "...",
        "premises": []
      }
    ]
  }
}

## Rules

1. The root node of the JSON document must be named `proof_tree`.
2. Every non-leaf node must contain the fields:
   - `rule`
   - `judgement`
   - `premises`
3. Premises must be listed in the same order as they appear in the applied typing rule.
4. All rule names must match those used in the lecture notes (e.g., `T-Assign`, `T-Var`, `T-Const`, `T-If`, `T-While`).
5. The JSON file must be syntactically valid.
6. The submitted proof tree should contain sufficient detail to reconstruct the full derivation automatically.

## Automated Marking

Your submission will be processed automatically. Therefore, the structure and rule names must follow the specified format exactly.

## Sample File

The sample JSON file in the folder T2-2 encodes a proof for the conditional statement:

if lo > 0 then w = w * 2

from the lecture slides and demonstrates the expected structure for a complete proof tree.
