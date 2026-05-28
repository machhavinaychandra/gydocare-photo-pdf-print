
from flask import Flask, render_template_string, request, send_file
from PIL import Image, ImageOps
import os
import math
import zipfile
import uuid

app = Flask(__name__)

generated_files = {}

# =====================================================
# HTML UI
# =====================================================

HTML = """

<!DOCTYPE html>

<html>

<head>

<title>Photo PDF Generator</title>

<meta name="viewport" content="width=device-width, initial-scale=1.0">

<style>

*{
    margin:0;
    padding:0;
    box-sizing:border-box;
}

body{

    font-family:Arial,sans-serif;

    background:
    linear-gradient(
        135deg,
        #0f172a,
        #1e293b
    );

    min-height:100vh;

    display:flex;
    justify-content:center;
    align-items:center;

    padding:20px;
}

.container{

    width:100%;
    max-width:520px;

    background:white;

    padding:40px;

    border-radius:24px;

    box-shadow:
    0 20px 60px rgba(0,0,0,0.3);
}

.title{

    text-align:center;

    font-size:34px;

    font-weight:bold;

    margin-bottom:10px;

    color:#111827;
}

.subtitle{

    text-align:center;

    color:#6b7280;

    line-height:1.6;

    margin-bottom:35px;
}

.upload-box{

    border:2px dashed #cbd5e1;

    border-radius:18px;

    padding:35px;

    text-align:center;

    background:#f8fafc;
}

.upload-box:hover{

    border-color:#2563eb;
}

.upload-icon{

    font-size:50px;

    margin-bottom:15px;
}

input[type=file]{

    margin-top:20px;

    width:100%;
}

.input-group{

    margin-top:25px;
}

.label{

    display:block;

    margin-bottom:10px;

    font-weight:600;

    color:#111827;
}

.input{

    width:100%;

    padding:15px;

    border-radius:14px;

    border:1px solid #d1d5db;

    font-size:16px;

    outline:none;
}

.input:focus{

    border-color:#2563eb;
}

.submit-btn{

    width:100%;

    margin-top:30px;

    padding:17px;

    border:none;

    border-radius:16px;

    background:#2563eb;

    color:white;

    font-size:18px;

    font-weight:bold;

    cursor:pointer;
}

.submit-btn:hover{

    background:#1d4ed8;
}

.download-btn{

    width:100%;

    margin-top:25px;

    padding:17px;

    border:none;

    border-radius:16px;

    background:#16a34a;

    color:white;

    font-size:18px;

    font-weight:bold;

    text-decoration:none;

    display:block;

    text-align:center;
}

.footer{

    margin-top:30px;

    text-align:center;

    color:#6b7280;

    line-height:1.7;

    font-size:14px;
}

</style>

</head>

<body>

<div class="container">

<div class="title">
Photo PDF Generator
</div>

<div class="subtitle">

Upload ZIP file containing photos.<br>

Auto generate printable aligned PDF.

</div>

<form method="POST" enctype="multipart/form-data">

<div class="upload-box">

<div class="upload-icon">
📁
</div>

<h3>
Upload ZIP File
</h3>

<input
type="file"
name="zipfile"
accept=".zip"
required
>

</div>

<div class="input-group">

<label class="label">
PDF File Name
</label>

<input
class="input"
type="text"
name="pdfname"
placeholder="example: album"
required
>

</div>

<button class="submit-btn" type="submit">

Generate PDF

</button>

</form>

DOWNLOAD_BUTTON

<div class="footer">

✔ 19 × 13 Inch Layout<br>
✔ 8.5cm × 5.5cm Photo Size<br>
✔ Auto Alignment<br>
✔ 25 Photos Per Page

</div>

</div>

</body>

</html>

"""

# =====================================================
# HOME PAGE
# =====================================================

@app.route("/", methods=["GET", "POST"])

def home():

    if request.method == "POST":

        try:

            uploaded_file = request.files["zipfile"]

            pdf_name = request.form["pdfname"]

            if pdf_name.strip() == "":
                pdf_name = "final_output"

            unique_id = str(uuid.uuid4())

            # =========================================
            # CREATE TEMP FOLDER
            # =========================================

            temp_folder = os.path.join(
                os.getcwd(),
                f"temp_{unique_id}"
            )

            os.makedirs(
                temp_folder,
                exist_ok=True
            )

            zip_path = os.path.join(
                temp_folder,
                "photos.zip"
            )

            uploaded_file.save(zip_path)

            # =========================================
            # EXTRACT ZIP
            # =========================================

            extract_folder = os.path.join(
                temp_folder,
                "photos"
            )

            os.makedirs(
                extract_folder,
                exist_ok=True
            )

            with zipfile.ZipFile(
                zip_path,
                "r"
            ) as zip_ref:

                zip_ref.extractall(extract_folder)

            # =========================================
            # SETTINGS
            # =========================================

            DPI = 300

            PAGE_WIDTH = int(19 * DPI)
            PAGE_HEIGHT = int(13 * DPI)

            PHOTO_WIDTH = int(
                (8.5 / 2.54) * DPI
            )

            PHOTO_HEIGHT = int(
                (5.5 / 2.54) * DPI
            )

            ROWS = 5
            COLS = 5

            MAX_IMAGES_PER_PAGE = 25

            TOTAL_GRID_WIDTH = (
                COLS * PHOTO_WIDTH
            )

            TOTAL_GRID_HEIGHT = (
                ROWS * PHOTO_HEIGHT
            )

            LEFT_MARGIN = (
                PAGE_WIDTH - TOTAL_GRID_WIDTH
            ) // 2

            TOP_MARGIN = (
                PAGE_HEIGHT - TOTAL_GRID_HEIGHT
            ) // 2

            SUPPORTED_FORMATS = (
                ".jpg",
                ".jpeg",
                ".png",
                ".webp",
                ".bmp"
            )

            # =========================================
            # LOAD IMAGES
            # =========================================

            image_files = []

            for root, dirs, files in os.walk(
                extract_folder
            ):

                for file in files:

                    if file.lower().endswith(
                        SUPPORTED_FORMATS
                    ):

                        image_files.append(
                            os.path.join(
                                root,
                                file
                            )
                        )

            image_files.sort()

            if len(image_files) == 0:

                return "No images found inside ZIP."

            # =========================================
            # CREATE PAGES
            # =========================================

            total_pages = math.ceil(
                len(image_files)
                / MAX_IMAGES_PER_PAGE
            )

            pdf_pages = []

            for page_number in range(total_pages):

                page = Image.new(
                    "RGB",
                    (
                        PAGE_WIDTH,
                        PAGE_HEIGHT
                    ),
                    "white"
                )

                start = (
                    page_number *
                    MAX_IMAGES_PER_PAGE
                )

                end = (
                    start +
                    MAX_IMAGES_PER_PAGE
                )

                current_images = image_files[start:end]

                for index, image_path in enumerate(
                    current_images
                ):

                    try:

                        img = Image.open(
                            image_path
                        ).convert("RGB")

                        img = ImageOps.contain(
                            img,
                            (
                                PHOTO_WIDTH,
                                PHOTO_HEIGHT
                            )
                        )

                        canvas = Image.new(
                            "RGB",
                            (
                                PHOTO_WIDTH,
                                PHOTO_HEIGHT
                            ),
                            "white"
                        )

                        x_offset = (
                            PHOTO_WIDTH -
                            img.width
                        ) // 2

                        y_offset = (
                            PHOTO_HEIGHT -
                            img.height
                        ) // 2

                        canvas.paste(
                            img,
                            (
                                x_offset,
                                y_offset
                            )
                        )

                        row = index // COLS
                        col = index % COLS

                        x = LEFT_MARGIN + (
                            col * PHOTO_WIDTH
                        )

                        y = TOP_MARGIN + (
                            row * PHOTO_HEIGHT
                        )

                        page.paste(
                            canvas,
                            (x, y)
                        )

                    except Exception as image_error:

                        print(image_error)

                pdf_pages.append(page)

            # =========================================
            # OUTPUT FOLDER
            # =========================================

            output_folder = os.path.join(
                os.getcwd(),
                "generated_pdfs"
            )

            os.makedirs(
                output_folder,
                exist_ok=True
            )

            safe_pdf_name = (
                pdf_name
                .replace("/", "_")
                .replace("\\", "_")
                .replace(":", "_")
            )

            output_pdf = os.path.join(
                output_folder,
                f"{safe_pdf_name}.pdf"
            )

            # =========================================
            # SAVE PDF
            # =========================================

            rgb_pages = []

            for p in pdf_pages:

                rgb_pages.append(
                    p.convert("RGB")
                )

            rgb_pages[0].save(
                output_pdf,
                "PDF",
                resolution=100.0,
                save_all=True,
                append_images=rgb_pages[1:]
            )

            generated_files[unique_id] = output_pdf

            # =========================================
            # DOWNLOAD BUTTON
            # =========================================

            download_button = f'''

            <a
            class="download-btn"
            href="/download/{unique_id}">

            Download PDF

            </a>

            '''

            return render_template_string(
                HTML.replace(
                    "DOWNLOAD_BUTTON",
                    download_button
                )
            )

        except Exception as e:

            return f"<h2>Error:</h2><pre>{str(e)}</pre>"

    return render_template_string(
        HTML.replace(
            "DOWNLOAD_BUTTON",
            ""
        )
    )

# =====================================================
# DOWNLOAD
# =====================================================

@app.route("/download/<file_id>")

def download(file_id):

    try:

        file_path = generated_files.get(file_id)

        if not file_path:

            return "File not found."

        if not os.path.exists(file_path):

            return "PDF missing."

        return send_file(
            file_path,
            as_attachment=True
        )

    except Exception as e:

        return str(e)

# =====================================================
# RUN
# =====================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )