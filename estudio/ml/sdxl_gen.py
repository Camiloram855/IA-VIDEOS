"""Genera una imagen con SDXL (+ IP-Adapter opcional para consistencia de personaje).
Se ejecuta DENTRO de .venv-ml (Python 3.12).

Uso: .venv-ml/Scripts/python.exe estudio/ml/sdxl_gen.py --prompt ... --salida out.png
     [--referencia hoja_personaje.png --ip_escala 0.65]
"""
import argparse


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--negativo", default="")
    ap.add_argument("--ancho", type=int, default=704)
    ap.add_argument("--alto", type=int, default=1280)
    ap.add_argument("--pasos", type=int, default=25)
    ap.add_argument("--guidance", type=float, default=6.5)
    ap.add_argument("--semilla", type=int, default=1234)
    ap.add_argument("--modelo", default="stabilityai/stable-diffusion-xl-base-1.0")
    ap.add_argument("--referencia", help="hoja de personaje para IP-Adapter")
    ap.add_argument("--ip_escala", type=float, default=0.65)
    ap.add_argument("--salida", required=True)
    args = ap.parse_args()

    import torch
    from diffusers import StableDiffusionXLPipeline

    # Protección de VRAM: la RTX 3060 Ti tiene 8 GB y Windows ya usa 2-3 GB
    libres = torch.cuda.mem_get_info()[0] / 1e9 if torch.cuda.is_available() else 99
    # con IP-Adapter (encoder de imagen extra) exigimos más margen
    umbral = 5.0 if args.referencia else 3.5
    if libres < umbral:
        raise SystemExit(f"VRAM libre insuficiente ({libres:.1f} GB). Cierra juegos/navegadores "
                         "o usa el motor pollinations.")

    pipe = StableDiffusionXLPipeline.from_pretrained(
        args.modelo, torch_dtype=torch.float16, variant="fp16", use_safetensors=True)
    try:
        pipe.vae.enable_tiling()      # diffusers >= 0.42
    except AttributeError:
        pipe.enable_vae_tiling()      # diffusers antiguos

    # IP-Adapter: cargar ANTES del offload para que sus módulos reciban los hooks
    ip_img = None
    if args.referencia:
        from PIL import Image as PILImage
        pipe.load_ip_adapter(
            "h94/IP-Adapter", subfolder="sdxl_models",
            weight_name="ip-adapter-plus_sdxl_vit-h.safetensors",
            image_encoder_folder="models/image_encoder")
        pipe.set_ip_adapter_scale(args.ip_escala)
        ip_img = PILImage.open(args.referencia).convert("RGB")

    if torch.cuda.is_available() and not args.referencia and libres > 6.5:
        pipe.to("cuda")
    elif torch.cuda.is_available():
        # con IP-Adapter o poca VRAM: mueve cada componente a la GPU solo cuando toca
        pipe.enable_model_cpu_offload()
    else:
        pipe.enable_model_cpu_offload()

    kwargs = {}
    if ip_img is not None:
        kwargs["ip_adapter_image"] = ip_img

    gen = torch.Generator("cpu").manual_seed(args.semilla)
    img = pipe(prompt=args.prompt, negative_prompt=args.negativo or None,
               width=args.ancho, height=args.alto,
               num_inference_steps=args.pasos, guidance_scale=args.guidance,
               generator=gen, **kwargs).images[0]
    img.save(args.salida)

    del pipe
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
