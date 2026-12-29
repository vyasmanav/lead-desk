"""Encode the actual replay as a 3:10 captioned WebM. Requires Pillow and FFmpeg."""

import argparse
import io
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont
from demo import replay
from desk import BASE, MODE


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument(
        "--font", default=os.getenv("DEMO_FONT", "C:/Windows/Fonts/segoeui.ttf")
    )
    args = parser.parse_args()
    rows = replay()
    scenes = [
        [
            "Lead Desk",
            "From enquiry to consultation",
            "Four synthetic enquiries enter the same workflow. The following records and messages come from demo.py running against an empty SQLite CRM.",
            "Website + Instagram  /  " + MODE,
        ]
    ]
    for r in rows:
        scenes.append(
            [
                r["title"],
                "Incoming " + r["source"] + " enquiry",
                r["message"],
                "Capture  /  normalized event",
            ]
        )
        fields = "   •   ".join(
            k.replace("_", " ") + ": " + str(v)
            for k, v in r["fields"].items()
            if v and k != "contact"
        )
        scenes.append(
            [
                r["title"],
                "Qualification evidence",
                fields
                or "No supported buying signals were extracted. Instructions inside a lead cannot set the score.",
                r["score"] + "  /  " + r["reason"],
            ]
        )
        scenes.append(
            [
                r["title"],
                "Routing decision",
                " → ".join([r["trail"][0][0]] + [pair[1] for pair in r["trail"]]),
                "CRM state  /  " + r["status"],
            ]
        )
        scenes.append(
            [
                r["title"],
                "Message history",
                r["outbox"][0]
                if r["outbox"]
                else "No outbound message. The record stays available in the CRM for future review.",
                "Simulated outbox  /  " + str(len(r["outbox"])) + " initial messages",
            ]
        )
        if "confirmation" in r:
            scenes.append(
                [
                    r["title"],
                    "The lead replies “Slot A”",
                    r["confirmation"],
                    "Booking state  /  "
                    + r["final"]
                    + "  /  webhook replay suppressed",
                ]
            )
    scenes.append(
        [
            "Evaluation",
            "Reproduce the evidence",
            "Run python evaluate.py for 30 labelled scenarios. Compare prompt variants, inspect errors, and check recall, routing, extraction, latency and cost.",
            "Repository  /  reports and test_workflow.py",
        ]
    )
    from functools import lru_cache

    @lru_cache(maxsize=12)
    def font(size):
        return ImageFont.truetype(args.font, size)

    encoder = subprocess.Popen(
        [
            args.ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "image2pipe",
            "-framerate",
            "1",
            "-c:v",
            "mjpeg",
            "-i",
            "pipe:0",
            "-c:v",
            "libvpx-vp9",
            "-pix_fmt",
            "yuv420p",
            "-b:v",
            "500k",
            str(BASE / "demo.webm"),
        ],
        stdin=subprocess.PIPE,
    )
    try:
        for index, (category, title, body, footer) in enumerate(scenes):
            image = Image.new("RGB", (1280, 720), "#112b30")
            draw = ImageDraw.Draw(image)
            draw.text(
                (72, 55),
                "LEAD DESK    /    WORKFLOW REPLAY",
                font=font(24),
                fill="#9feac9",
            )
            draw.text(
                (1120, 55),
                f"{index + 1:02} / {len(scenes)}",
                font=font(23),
                fill="#b2c4bd",
            )
            draw.rounded_rectangle((72, 135, 1208, 566), radius=12, fill="#e7f0e9")
            draw.text((116, 172), category, font=font(26), fill="#32735e")
            draw.text((116, 229), title, font=font(49), fill="#152e30")
            lines = [""]
            for word in body.split():
                candidate = (lines[-1] + " " + word).strip()
                if draw.textlength(candidate, font=font(34)) > 1020:
                    lines.append(word)
                else:
                    lines[-1] = candidate
            draw.multiline_text(
                (116, 337), "\n".join(lines), font=font(34), spacing=10, fill="#152e30"
            )
            draw.text((72, 603), footer, font=font(23), fill="#c5e2d6")
            draw.rectangle(
                (0, 710, int(1280 * (index + 1) / len(scenes)), 720), fill="#64ceaa"
            )
            buf = io.BytesIO()
            image.save(buf, format="JPEG", quality=92)
            for second in range(10):
                encoder.stdin.write(buf.getvalue())
    finally:
        encoder.stdin.close()
    if encoder.wait():
        raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    main()
