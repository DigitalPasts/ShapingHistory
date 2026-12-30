"""The published DINOv2 (ViT-B/14, Oquab et al. 2023), LoRA layers for adapting it, and loading of finished runs."""
import contextlib
import json
import timm
import torch
from torch import nn

NAME = 'vit_base_patch14_dinov2.lvd142m'      # timm's copy of facebookresearch/dinov2 dinov2_vitb14, Apache 2.0


def device(): return 'cuda' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu'


def autocast(dev): return torch.autocast('cuda', torch.bfloat16) if dev == 'cuda' else contextlib.nullcontext()


def published(): return timm.create_model(NAME, pretrained=True, num_classes=0, img_size=224, dynamic_img_size=True)


def features(net, x):
    """1536 numbers per tablet: 768 from the class token, then 768 from the average of the patches."""
    f = net.forward_features(x)
    return torch.cat([f[:, 0], f[:, 1:].mean(1)], 1)


class LoRA(nn.Module):
    """A frozen linear layer plus a small trainable one of rank r, which starts at zero."""

    def __init__(self, base, r):
        super().__init__()
        self.base, self.a, self.b = base, nn.Linear(base.in_features, r, bias=False), nn.Linear(r, base.out_features, bias=False)
        nn.init.zeros_(self.b.weight)

    def forward(self, x): return self.base(x) + self.b(self.a(x))


def add_lora(net, r):
    for p in net.parameters(): p.requires_grad_(False)
    for b in net.blocks: b.attn.qkv = LoRA(b.attn.qkv, r)
    return net


def lora_state(net): return {k: v.cpu() for k, v in net.state_dict().items() if '.qkv.a.' in k or '.qkv.b.' in k}


class Classifier(nn.Module):
    def __init__(self, classes):
        super().__init__()
        self.net, self.head = published(), nn.Linear(1536, classes)

    def forward(self, x): return self.head(features(self.net, x))


def load(model):
    """`published`, or the folder of a run. Returns the network, and the classifier layer of a fine-tuned run (otherwise None)."""
    if model == 'published': return published().eval(), None
    s, w = json.load(open(model + '/settings.json')), torch.load(model + '/best.pt', map_location='cpu', weights_only=True)
    if s['kind'] == 'adapted':
        net = add_lora(published(), s['rank'])
        missing, extra = net.load_state_dict(w, strict=False)
        assert not extra and not any('.qkv.a.' in k or '.qkv.b.' in k for k in missing)
        return net.eval(), None
    c = Classifier(len(s['classes'])); c.load_state_dict(w)
    return c.net.eval(), c.head.eval()
