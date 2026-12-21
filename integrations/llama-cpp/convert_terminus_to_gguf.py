#!/usr/bin/env python3
"""Strict Terminus-1 bridge to an unmodified llama.cpp converter.

Does not replace the vocabulary, merges, token IDs, weights or chat template.
Maps only the verified Terminus tokenizer to llama.cpp's existing spark2_5
pre-tokenizer. Other models/tokenizers fail closed. Requires a local model copy.
"""
import argparse,hashlib,json,runpy,sys
from pathlib import Path
TOKENIZER_SHA256='443af19624d09c11f12c4f8ae79ad7534c152692922e81663541af37ba9eb480'
PRETOKENIZER_HASH='3fff3583541d5cb4a8f02bd0f569c2dc526e363a8a6c1e1bf08e0254a5cf0ab7'


def verify_model(path):
    raw=(path/'tokenizer.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=TOKENIZER_SHA256:raise ValueError('Unrecognized tokenizer artifact; refusing automatic mapping')
    cfg=json.loads((path/'config.json').read_text())
    if cfg.get('architectures')!=['Spark2_5ForCausalLM'] or cfg.get('model_type')!='spark2_5' or cfg.get('vocab_size')!=65536:raise ValueError('This helper supports the published Terminus-1 assistant only')
    tc=json.loads((path/'tokenizer_config.json').read_text())
    if tc.get('tokenizer_class')!='PreTrainedTokenizerFast':raise ValueError('Use the repaired tokenizer_config.json from the model repository (PreTrainedTokenizerFast)')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--llama-cpp',type=Path,required=True);parser.add_argument('--model',type=Path,required=True)
    args,extra=parser.parse_known_args();model=args.model.resolve();root=args.llama_cpp.resolve();verify_model(model)
    if any(a in ['--remote','--mmproj','--mtp','--dspark'] for a in extra):parser.error('Local text-model conversion only')
    converter=root/'convert_hf_to_gguf.py'
    if not converter.is_file():parser.error('llama.cpp converter not found')
    sys.path[:0]=[str(root),str(root/'gguf-py')]
    from conversion.spark2_5 import Spark2_5Model
    from conversion.base import TextModel
    import ast
    tree=ast.parse((root/'conversion/base.py').read_text());method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='get_vocab_base_pre')
    probe=next(n.value.value for n in ast.walk(method) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='chktxt' for t in n.targets))
    original=TextModel.get_vocab_base_pre
    def terminus_pre(self,tokenizer):
        if self.dir_model.resolve()!=model:return original(self,tokenizer)
        observed=hashlib.sha256(str(tokenizer.encode(probe)).encode()).hexdigest()
        if observed!=PRETOKENIZER_HASH:raise ValueError('Tokenizer encoding changed; refusing pre-tokenizer mapping')
        print('Verified Terminus-1 custom 65K vocabulary; using stock Spark pre-tokenizer.',file=sys.stderr)
        return 'spark2_5'
    Spark2_5Model.get_vocab_base_pre=terminus_pre
    sys.argv=[str(converter),str(model),*extra]
    runpy.run_path(str(converter),run_name='__main__')

if __name__=='__main__':main()
