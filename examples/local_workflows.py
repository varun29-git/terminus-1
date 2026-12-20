#!/usr/bin/env python3
"""Run two synthetic, grounded workflows with the public Terminus MLX build."""
import argparse
import json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workflow', choices=['documents', 'orders'])
    parser.add_argument('--model', default='compactintelligence-ai/Terminus-1-MLX-4bit')
    args = parser.parse_args()
    from mlx_lm import load, generate

    model, tokenizer = load(
        args.model,
        tokenizer_config={'trust_remote_code': True},
        trust_remote_code=True,
    )
    if args.workflow == 'documents':
        system = (
            'Answer using only the supplied documents. Include the source ID. '
            'If the documents do not answer the question, say UNKNOWN.'
        )
        request = (
            '[POLICY-1] Standard delivery takes 3 to 5 business days.\n'
            '[POLICY-2] Express delivery takes 1 to 2 business days.\n\n'
            'Question: Express delivery में कितने business days लगते हैं?'
        )
    else:
        system = (
            'You are a customer support assistant. Use the tool result as evidence. '
            'Answer with a JSON object containing only order_id and status. '
            'Copy both values exactly from the tool result.'
        )
        result = {'order_id': 'CI-DEMO-1042', 'status': 'SHIPPED'}
        request = (
            'Customer: मेरे ऑर्डर CI-DEMO-1042 का status बताओ।\n'
            'Result from lookup_order, already executed: ' + json.dumps(result)
        )
    prompt = tokenizer.apply_chat_template(
        [{'role': 'system', 'content': system}, {'role': 'user', 'content': request}],
        tokenize=False, add_generation_prompt=True, enable_thinking=False,
    )
    print(generate(model, tokenizer, prompt=prompt, max_tokens=256))


if __name__ == '__main__':
    main()
