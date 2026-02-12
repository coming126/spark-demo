import csv
import os
import re
import time
import random
import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options

class spider(object):
    def __init__(self):
        self.city = None
        self.type = None
        self.page = 1
        self.spiderurl = 'https://www.lagou.com/wn/jobs?fromSearch=true&kd=%s&city=%s&pn=%s'
        self.options = self._init_options()
        self.browser = self.startBrower()
        self.has_empty_page = False

    def _init_options(self):
        options = Options()
        # 随机User-Agent
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Safari/605.1.15",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/117.0",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
        ]
        options.add_argument(f"user-agent={random.choice(self.user_agents)}")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--disable-blink-features=AutomationControlled")
        return options
    def set_params(self,type,city,page):
        self.city = city
        self.type = type
        self.page = page
        self.has_empty_page = False

    def startBrower(self):
        browser = webdriver.Edge(options=self.options)
        browser.get('https://www.lagou.com/')
        cookies="""Hm_lvt_4233e74dff0ae5bd0a3d81c6ccf756e6=1752054515; user_trace_token=20250709174834-46ae9f3b-7eac-49b7-a8cb-babb783d62d4; LGUID=20250709174834-dd4256c4-c655-413d-b445-731472e4a2c7; _ga=GA1.2.1376018735.1752054515; _ga_DDLTLJDLHH=GS2.2.s1752054515$o1$g1$t1752054673$j60$l0$h0; gate_login_token=v1####f06d6f47701cdcb4938608d91030afa8d8839bac5b8eda7c811f39892c3b3df0; LG_HAS_LOGIN=1; privacyPolicyPopup=false; sensorsdata2015session=%7B%7D; LG_LOGIN_USER_ID=v1####f5c1d0aa73dd7be325b108c24766d6fb3b727b112c9b29fb2778d3eea66edc8c; _putrc=DE2674E637C88B10123F89F2B170EADC; login=true; unick=com+min; X_HTTP_TOKEN=005c35ed6cef07285478752571a097cdfa3878e304; sensorsdata2015jssdkcross=%7B%22distinct_id%22%3A%22197ee963d90b38-0e1f1fb95c2fe58-4c657b58-921600-197ee963d911312%22%2C%22first_id%22%3A%22%22%2C%22props%22%3A%7B%22%24latest_traffic_source_type%22%3A%22%E7%9B%B4%E6%8E%A5%E6%B5%81%E9%87%8F%22%2C%22%24latest_search_keyword%22%3A%22%E6%9C%AA%E5%8F%96%E5%88%B0%E5%80%BC_%E7%9B%B4%E6%8E%A5%E6%89%93%E5%BC%80%22%2C%22%24latest_referrer%22%3A%22%22%2C%22%24os%22%3A%22Windows%22%2C%22%24browser%22%3A%22Chrome%22%2C%22%24browser_version%22%3A%22138.0.0.0%22%7D%2C%22%24device_id%22%3A%22197ee963d90b38-0e1f1fb95c2fe58-4c657b58-921600-197ee963d911312%22%7D"""
        for cookie in cookies.split(';'):
            if cookie.strip():
                key, value = cookie.strip().split('=', 1)
                cookie_dict = {
                    'name': key.strip(),
                    'value': value.strip(),
                    'domain': '.lagou.com'
                }
                browser.add_cookie(cookie_dict)
        browser.refresh()
        return browser

    def close_browser(self):
        self.browser.quit()

    def _random_scroll(self):
        scroll_height = self.browser.execute_script("return document.body.scrollHeight")
        if scroll_height < 500:
            return
        for _ in range(random.randint(2, 4)):
            scroll_pos = random.randint(100, scroll_height - 300)
            self.browser.execute_script(f"window.scrollTo(0, {scroll_pos});")
            time.sleep(random.uniform(0.6, 1.8))
    def _check_captcha(self):
        try:
            self.browser.find_element(By.XPATH, '//div[contains(@class, "captcha")]')
            return True
        except:
            return False

    def _handle_captcha(self):
        print("\n检测到验证码！请在浏览器中完成验证后按回车继续...")
        input()
        self.browser.refresh()
        time.sleep(3)

    def _smart_sleep(self):
        hour = datetime.datetime.now().hour
        if 23 <= hour or hour <= 6:
            return random.uniform(2.5, 4.5)
        elif 9 <= hour <= 18:
            return random.uniform(5.5, 8.5)
        else:
            return random.uniform(3.5, 6.5)
    def main(self,page):
        if self.has_empty_page:
            return
        if self.page>page:return
        print(f"正在爬取 {self.type} - {self.city} - 第{self.page}页")
        url = self.spiderurl % (self.type, self.city, self.page)
        self.browser.get(url)
        time.sleep(self._smart_sleep())

        if self._check_captcha():
            self._handle_captcha()

        try:
            self.browser.find_element(by=By.XPATH,
                                      value='//*[@id="jobList"]/div[@class="list__YibNq"]/div[@class="item__10RTO"]')
        except:
            print(f"第{self.page}页无数据，跳过")
            self.has_empty_page = True
            return

        self._random_scroll()
        success_count = 0

        job_list=self.browser.find_elements(by=By.XPATH,value='//*[@id="jobList"]/div[@class="list__YibNq"]/div[@class="item__10RTO"]')
        for index,job in enumerate(job_list):
            try:
                title=job.find_element(by=By.XPATH,value='.//div[@class="p-top__1F7CL"]/a').text
                companyTitle=job.find_element(by=By.XPATH,value='.//div[@class="company-name__2-SjF"]/a').text
                salary=job.find_element(by=By.XPATH,value='.//div[@class="p-bom__JlNur"]/span').text
                salary=re.findall('\d+',salary)
                minSalary=int(salary[0])*1000
                maxSalary=int(salary[1])*1000
                double=job.find_element(by=By.XPATH,value='.//div[@class="p-bom__JlNur"]').get_attribute('textContent').split('/')
                workExperience = double[0].split('k')[2].strip()
                education = double[1].strip()
                try:
                    totalTag=job.find_element(by=By.XPATH,value='.//div[@class="company__2EsC8"]/div[@class="industry__1HBkr"]').text
                    companyPeople=re.findall('\d+',totalTag)
                except:
                    totalTag="无"
                    companyPeople=[10]
                try:
                    #companyPeople[1]
                    companyPeople='-'.join(companyPeople)
                except:
                    companyPeople=[0]

                tagList=job.find_elements(by=By.XPATH,value='.//div[@class="ir___QwEG"]/span')
                tagData=[]
                for tag in tagList:
                    tagData.append(tag.text)
                workTag='/'.join(tagData)
                try:
                    welfare=job.find_element(by=By.XPATH,value='.//div[@class="item-bom__cTJhu"]/div[@class="il__3lk85"]').text.replace('“',"")
                    welfare.replace("”","")
                except:
                    welfare='无'
                imgSrc=job.find_element(by=By.XPATH,value='.//div[@class="com-logo__1QOwC"]/img').get_attribute("src")
                self.save_to_csv([self.type,title,companyTitle,minSalary,maxSalary,workExperience,education,totalTag,companyPeople,workTag,welfare,imgSrc,self.city])
                success_count += 1
            except Exception as e:
                print(f"解析第{index + 1}个职位出错: {e}")
                continue

        print(f"第{self.page}页解析完成，成功保存{success_count}/{len(job_list)}条数据")
        self.page+=1
        if random.random() < 0.03:
            rest_time = random.uniform(8, 15)
            print(f"随机休息{rest_time:.1f}秒")
            time.sleep(rest_time)
        else:
            time.sleep(self._smart_sleep())
        self.main(page)

    def save_to_csv(self,rowData):
        with open('../spark/job_Data.csv', 'a', encoding='utf-8', newline='') as f:
            writer=csv.writer(f)
            writer.writerow(rowData)
    def init(self):
        if not os.path.exists('./job_Data.csv'):
            with open('../spark/job_Data.csv', 'w', encoding='utf-8', newline='') as wf:
                writer=csv.writer(wf)
                writer.writerow(['type','title','companyTitle','minSalary','maxSalary','workExperience','education','totalTag','companyPeople','workTag','welfare','imgSrc','city'])

if __name__=="__main__":
    spiderObi = spider()
    #spiderObi.init()
    cityList = ['北京', '上海', '深圳', '广州', '杭州', '成都', '南京', '武汉', '西安', '厦门', '长沙']
    typeList = ['java', 'python', 'c++', 'c#', 'php', 'javascript','hadoop', 'Ruby', 'node.js', 'go', 'asp']
    random.shuffle(cityList)  # 打乱城市顺序
    random.shuffle(typeList)  # 打乱类型顺序
    for city in cityList:
        for type in typeList:
            print(f"\n开始爬取 {type} - {city} 的职位")
            spiderObi.set_params(type,city,1)
            spiderObi.main(20)
            time.sleep(random.uniform(10, 15))
    spiderObi.close_browser()
    print("爬取完成！数据已保存到 ../spark/jobs.csv")