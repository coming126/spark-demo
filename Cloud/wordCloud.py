from wordcloud import WordCloud
from utils.getChartData import *
import jieba
from matplotlib import pylab as plt
import numpy as np
from PIL import Image
from pyspark.sql import SparkSession
import os
import traceback

def ss() -> SparkSession:
    os.environ['HADOOP_HOME'] = r'F:\hadoop-3.1.0'
    os.environ['JAVA_HOME'] = r'F:\jdk\jdk1.8\jdk8'

    os.environ['PYSPARK_PYTHON'] = r'E:\anaconda\envs\pyspark310\python.exe'
    os.environ['PYSPARK_DRIVER_PYTHON'] = r'E:\anaconda\envs\pyspark310\python.exe'
    return SparkSession.builder \
        .master("local[*]") \
        .config("spark.driver.extraClassPath",
                r"F:\mysql_driver\mysql-connector-j-8.0.31.jar")\
        .getOrCreate()


def get_img(targetImgSrc, resImgSrc):
    try:
        # 检查源文件是否存在
        if not os.path.exists(targetImgSrc):
            print(f"错误：源文件不存在 - {targetImgSrc}")
            return

        # 确保输出目录存在
        output_dir = os.path.dirname(resImgSrc)
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        # 获取数据

        jobDataList = getjobData()
        jobDataList.createOrReplaceTempView("jobData")
        #data = spark.sql("select title from jobData").collect()
        data = spark.sql("select welfare from jobData").collect()

        # 提取文本
        text = ''
        for row in data:
            if row[0]:
                try:
                    text += row[0]
                except:
                    continue
        if not text.strip():
            print("警告：没有提取到有效文本！")
            return

        # 分词处理
        data_cut = jieba.cut(text, cut_all=False)
        string = ' '.join(data_cut)

        # 调试：输出文本信息
        print(f"文本长度: {len(string)} 字符")
        print(f"分词样本: {string[:100]}...")

        # 处理黑白遮罩图片
        try:
            # 直接读取为灰度图
            img = Image.open(targetImgSrc).convert("L")

            # 调整图片大小
            img = img.resize((1200, 800), Image.LANCZOS)

            # 二值化处理（阈值可调整）
            threshold = 127
            img_binary = img.point(lambda p: 0 if p < threshold else 255)

            # 转换为NumPy数组
            img_arr = np.array(img_binary)

            # 分析遮罩
            black_pixels = np.sum(img_arr == 0)
            total_pixels = img_arr.size
            black_ratio = black_pixels / total_pixels

            print(f"遮罩分析: 总像素={total_pixels}, 黑色像素={black_pixels}, 占比={black_ratio:.2%}")

            if black_ratio < 0.1:  # 如果黑色区域不足10%
                print("警告：黑色区域过少，词云可能无法正确生成！")

        except Exception as e:
            print(f"图片处理错误: {e}")
            traceback.print_exc()
            return

        # 创建词云对象
        wc = WordCloud(
            font_path='STHUPO.TTF',
            background_color='white',
            mask=img_arr,
            width=2000,
            height=1200,
            contour_width=0,  # 移除轮廓线
            contour_color='none',  # 确保没有轮廓颜色
            max_words=300,
            min_font_size=6,
            max_font_size=120
        )

        # 生成词云
        try:
            wc.generate_from_text(string)
        except ValueError as e:
            print(f"词云生成错误: {e}")
            # 尝试无遮罩生成
            print("尝试无遮罩生成...")
            wc = WordCloud(
                font_path='STHUPO.TTF',
                background_color='white',
                width=2000,
                height=1200,
                max_words=300,
                min_font_size=6,
                max_font_size=120
            )
            wc.generate_from_text(string)

        # 保存图片
        plt.figure(figsize=(15, 12), dpi=300)
        plt.imshow(wc, interpolation='bilinear')
        plt.axis('off')
        plt.tight_layout(pad=0)
        plt.savefig(resImgSrc + '.png', dpi=300, bbox_inches='tight')
        print(f"词云已保存到: {resImgSrc}.png")

    except Exception as e:
        print(f"错误: {e}")
        traceback.print_exc()


if __name__ == '__main__':
    spark = ss()
    try:
        # 使用绝对路径
        target = os.path.abspath('../static/cloudlmg/black.png')
        output = os.path.abspath('../static/wordCloud/welfareCloud')
        get_img(target, output)
    finally:
        spark.stop()