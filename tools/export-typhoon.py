"""Makes the Typhoon ASR Edge files PoodPim downloads (release tag model-typhoon-1) from
typhoon-ai/typhoon-asr-edge-streaming on Hugging Face (CC-BY-SA-4.0):

  encoder-typhoon.onnx        FastConformer encoder, full attention context
  decoder_joint-typhoon.onnx  prediction network + joint (vocabulary, blank, 5 TDT durations)
  tokens-typhoon.txt          the 2048 SentencePiece pieces, one per line (blank = 2048)

  pip install torch --index-url https://download.pytorch.org/whl/cpu
  pip install "nemo_toolkit[asr]" onnx onnxruntime
  python tools/export-typhoon.py <typhoon_asr_edge_streaming.nemo> <out dir> [clip.wav ...]

PoodPim encodes a whole utterance at once, so the encoder is exported with full context
([-1, -1], the teacher mode the streaming contexts were distilled from), not a streaming one.
For each clip given, NeMo's own transcript is printed, to compare with `poodpim transcribe`.
"""
import os
import sys

import nemo.collections.asr as nemo_asr
import onnx

sys.stdout.reconfigure(encoding="utf-8")  # Thai transcripts on a Windows console
nemo_path, out = sys.argv[1], sys.argv[2]
clips = sys.argv[3:]
os.makedirs(out, exist_ok=True)

model = nemo_asr.models.ASRModel.restore_from(nemo_path, map_location="cpu").eval()
model.encoder.set_default_att_context_size([-1, -1])
if hasattr(model, "cur_decoder"):
    model.change_decoding_strategy(decoder_type="rnnt")  # the TDT head, not CTC
    model.set_export_config({"decoder_type": "rnnt"})
model.export(os.path.join(out, "typhoon.onnx"), onnx_opset_version=17)

vocab = list(model.joint.vocabulary)
assert len(vocab) == 2048, len(vocab)
with open(os.path.join(out, "tokens-typhoon.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(vocab) + "\n")

for name in ("encoder-typhoon.onnx", "decoder_joint-typhoon.onnx"):
    g = onnx.load(os.path.join(out, name), load_external_data=False).graph
    shape = lambda v: [d.dim_param or d.dim_value for d in v.type.tensor_type.shape.dim]
    print(name)
    print("  in: ", [(i.name, shape(i)) for i in g.input])
    print("  out:", [(o.name, shape(o)) for o in g.output])

for clip in clips:
    hyp = model.transcribe([clip], batch_size=1, verbose=False)[0]
    print(f"{clip}\t{getattr(hyp, 'text', hyp)}")
