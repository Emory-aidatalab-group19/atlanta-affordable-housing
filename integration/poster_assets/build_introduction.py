"""Prepare the current concept illustration for poster insertion without changing its pixels."""
from pathlib import Path
from PIL import Image
OUT=Path(__file__).resolve().parent
image_path=OUT/'introduction_visual.png'
im=Image.open(image_path);width=7.2;height=width*im.height/im.width
im.save(OUT/'introduction_poster.png',dpi=(im.width/width,im.width/width))
try:
 from reportlab.pdfgen import canvas
 from reportlab.lib.utils import ImageReader
 c=canvas.Canvas(str(OUT/'introduction_poster.pdf'),pagesize=(width*72,height*72))
 c.setTitle('Housing Need and Environmental Conditions - conceptual illustration')
 c.drawImage(ImageReader(image_path),0,0,width=width*72,height=height*72,mask='auto');c.showPage();c.save()
except ImportError:
 print('PDF export requires reportlab; PNG prepared without resampling.')
print('Prepared current introduction illustration:',width,round(height,3),'inches')
