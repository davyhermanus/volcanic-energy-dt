"""Candidate VIGIA architecture: strict loading and backbone smoke test only."""
from pathlib import Path
import hashlib, json, subprocess, sys
import torch
from torch import nn

ROOT = Path(__file__).resolve().parent
BASE = ROOT / 'models' / 'VIGIA-PlumeNet'
SOURCE = BASE / 'dinov2_source'
WEIGHTS = BASE / 'VIGIAPlumeNet_Dinov2_s14reg_6classes.pth'
OUT = ROOT / 'results' / 'F1C' / 'F1C_03D_strict_load.json'
EXPECTED = '5627618a440a80a86f73525a53cb90a7f61e5c2e06a0c8926ae9600f79f561a1'

def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    report = {'status': 'failed', 'torch': torch.__version__, 'device': 'cpu',
              'training': False, 'segmentation_forward_verified': False}
    try:
        report['checkpoint_sha256'] = hashlib.sha256(WEIGHTS.read_bytes()).hexdigest()
        if report['checkpoint_sha256'] != EXPECTED:
            raise ValueError('Checkpoint differs from previously audited file')
        report['dinov2_commit'] = subprocess.check_output(['git','-C',str(SOURCE),'rev-parse','HEAD'], text=True).strip()
        report['dinov2_git_status'] = subprocess.check_output(['git','-C',str(SOURCE),'status','--porcelain'], text=True).strip()
        if report['dinov2_git_status']:
            raise RuntimeError('Source tree has local changes; review before executing')
        sys.path.insert(0, str(SOURCE))
        from dinov2.hub.backbones import dinov2_vits14_reg
        model = nn.Module()
        model.backbone = dinov2_vits14_reg(pretrained=False)
        model.l1 = nn.Linear(384,512)
        model.out = nn.Conv2d(512,6,3,padding=1)
        state = torch.load(WEIGHTS, map_location='cpu', weights_only=True)
        if not all(k.startswith('module.') and torch.is_tensor(v) for k,v in state.items()):
            raise ValueError('Unexpected checkpoint format')
        state = {k.removeprefix('module.'):v for k,v in state.items()}
        report['tensor_count'] = len(state)
        report['tensor_elements'] = sum(v.numel() for v in state.values())
        expected = model.state_dict()
        report['missing_keys'] = sorted(expected.keys()-state.keys())
        report['unexpected_keys'] = sorted(state.keys()-expected.keys())
        report['shape_mismatches'] = {k:[list(state[k].shape),list(expected[k].shape)] for k in state.keys() & expected.keys() if state[k].shape != expected[k].shape}
        model.load_state_dict(state, strict=True)
        report['strict_loading'] = True
        model.eval()
        with torch.inference_mode():
            tokens = model.backbone.forward_features(torch.zeros(1,3,518,518))['x_norm_patchtokens']
            report['patch_token_shape'] = list(tokens.shape)
            report['finite_patch_tokens'] = bool(torch.isfinite(tokens).all())
            if tuple(tokens.shape) != (1,1369,384) or not report['finite_patch_tokens']:
                raise RuntimeError('Backbone smoke test failed')
            projected = model.l1(tokens).transpose(1,2).reshape(1,512,37,37)
            logits = model.out(projected)
            report['candidate_head_shape'] = list(logits.shape)
            report['finite_candidate_head'] = bool(torch.isfinite(logits).all())
            if not report['finite_candidate_head']:
                raise RuntimeError('Candidate head smoke test failed')
        report['status'] = 'passed'
    except Exception as exc:
        report['error'] = repr(exc)
        raise
    finally:
        OUT.write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps(report, indent=2))
        print('Report:', OUT)

if __name__ == '__main__':
    main()
