"""Tokenizzazione in-process per Colab free (RAM 12.7 GB).

Lo script omnivoice.scripts.extract_audio_tokens va in OOM-kill su una VM
da 12.7 GB anche con 4 campioni, per due fonti separate di duplicazione:

1. ProcessPoolExecutor con start method "spawn": ogni worker re-importa
   torch + transformers e ricarica il tokenizer (centinaia di MB a copia).
2. mp.Manager() per la coda dei rank GPU: anche il SyncManager e' un
   processo spawnato che si trascina dietro le stesse importazioni.
3. Il DataLoader di streaming con --loader_workers di default 24: altri
   N processi spawn. Qui lo portiamo a 0: il decoding audio resta nel
   processo principale.

Misura diretta sulla VM: il caricamento del tokenizer in-process chiede
solo ~1.6 GB di picco (torch 0.5 GB + modello su GPU). Il problema non e'
il modello, e' la duplicazione dei processi.

Questo script riusa la STESSA pipeline (process_init, process_single_sample,
stessi shard tar+jsonl in output) sostituendo executor e manager con
equivalenti in-process: una sola copia di tutto, output identico.
"""
import queue
import sys
from concurrent.futures import Future

import omnivoice.scripts.extract_audio_tokens as E


class FakeExec:
    """Executor sincrono: nessun worker spawnato, una sola copia del modello."""

    def __init__(self, max_workers=None, initializer=None, initargs=()):
        if initializer:
            initializer(*initargs)

    def submit(self, fn, *a, **k):
        f = Future()
        try:
            f.set_result(fn(*a, **k))
        except BaseException as e:
            f.set_exception(e)
        return f

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def shutdown(self, *a, **k):
        pass


class FakeManager:
    """Sostituisce mp.Manager(): la rank queue diventa una queue.Queue locale."""

    def Queue(self, *a, **k):
        return queue.Queue()

    def shutdown(self):
        pass

    def __getattr__(self, name):
        return lambda *a, **k: None


def main():
    E.ProcessPoolExecutor = FakeExec
    E.mp.Manager = lambda *a, **k: FakeManager()
    for s in ["dev", "train"]:
        sys.argv = [
            "x", "--input_jsonl", f"data/cml_it/{s}.jsonl",
            "--tar_output_pattern", f"data/tok/{s}/audios/shard-%06d.tar",
            "--jsonl_output_pattern", f"data/tok/{s}/txts/shard-%06d.jsonl",
            "--tokenizer_path", "bosonai/higgs-audio-v2-tokenizer",
            "--nj_per_gpu", "1", "--shuffle", "True",
            "--loader_workers", "0",
        ]
        print(f"=== tokenizing {s}", flush=True)
        E.main()


if __name__ == "__main__":
    main()
