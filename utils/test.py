class Interest:
    """模拟兴趣对象类，替代实际的数据库模型"""

    def __init__(self):
        self.view_count = 0
        self.total_duration = 0
        self.avg_duration = 0
        self.last_duration = 0
        self.job_title = None
        self.company = None
        self.city = None
        self.interest_score = 0

    def save(self):
        """模拟保存方法，实际项目中可能是保存到数据库"""
        pass


# 原函数保持不变
def calculate_interest_score(avg_duration, view_count, last_duration):
    """
    计算兴趣评分（0-100分）
    规则：
    - 平均停留时长得分：30秒 = 60分，封顶60分
    - 浏览次数得分：每次5分，4次封顶20分
    - 最近停留时长得分：20秒 = 20分，封顶20分
    """
    duration_score = min(int(avg_duration * 2), 60)
    view_score = min(view_count * 5, 20)
    recent_score = min(last_duration, 20)

    return duration_score + view_score + recent_score


def update_interest_stats(interest, duration, job_title=None, company=None, city=None):
    """
    更新兴趣对象的统计数据
    返回更新后的interest对象
    """
    # 首次记录
    if interest.view_count == 0:
        interest.view_count = 1
        interest.total_duration = duration
        interest.avg_duration = duration
        interest.last_duration = duration
    else:
        # 更新统计数据
        interest.view_count += 1
        interest.total_duration += duration
        interest.avg_duration = interest.total_duration / interest.view_count
        interest.last_duration = duration

    # 更新职位信息
    if job_title:
        interest.job_title = job_title
    if company:
        interest.company = company
    if city:
        interest.city = city

    # 重新计算兴趣评分
    interest.interest_score = calculate_interest_score(
        interest.avg_duration,
        interest.view_count,
        interest.last_duration
    )

    interest.save()
    return interest


def get_interest_level(score):
    """根据评分获取兴趣等级"""
    if score >= 80:
        return '非常感兴趣'
    elif score >= 60:
        return '比较感兴趣'
    elif score >= 40:
        return '一般感兴趣'
    elif score >= 20:
        return '不太感兴趣'
    else:
        return '不感兴趣'


# 测试函数
def test_interest_functions():
    """测试所有兴趣相关函数"""
    print("=== 开始测试兴趣评分相关函数 ===\n")

    # 测试1：测试calculate_interest_score的边界条件
    print("1. 测试calculate_interest_score函数：")
    test_cases = [
        (30, 4, 20, 100),  # 满分场景
        (15, 2, 10, 50),  # 普通场景（15*2=30 + 2*5=10 + 10=50）
        (60, 10, 30, 100),  # 超过封顶值（60 + 20 + 20=100）
        (0, 0, 0, 0),  # 零值场景
        (25, 3, 15, 80),  # 刚好80分（非常感兴趣：25*2=50 + 3*5=15 +15=80）
        (10, 1, 5, 30),  # 30分（不太感兴趣：10*2=20 +1*5=5 +5=30）
    ]

    for avg_dur, view_cnt, last_dur, expected in test_cases:
        actual = calculate_interest_score(avg_dur, view_cnt, last_dur)
        status = "✅ 成功" if actual == expected else f"❌ 失败 (预期:{expected}, 实际:{actual})"
        print(f"   平均时长{avg_dur}s, 浏览{view_cnt}次, 最近时长{last_dur}s: 得分{actual} {status}")

    # 测试2：测试update_interest_stats函数
    print("\n2. 测试update_interest_stats函数：")
    # 首次访问
    interest1 = Interest()
    update_interest_stats(interest1, 30, "软件工程师", "科技公司", "北京")
    status1 = "✅ 成功" if (interest1.view_count == 1 and interest1.avg_duration == 30 and
                           interest1.job_title == "软件工程师" and interest1.interest_score == 90) else "❌ 失败"
    print(
        f"   首次访问（30秒）: 浏览次数{interest1.view_count}, 平均时长{interest1.avg_duration}s, 评分{interest1.interest_score} {status1}")

    # 第二次访问
    update_interest_stats(interest1, 20)
    expected_avg = 25  # (30+20)/2 = 25
    expected_score = 80  # min(25*2,60)=50 + min(2*5,20)=10 + min(20,20)=20 = 80
    status2 = "✅ 成功" if (interest1.view_count == 2 and interest1.avg_duration == expected_avg and
                           interest1.interest_score == expected_score) else "❌ 失败"
    print(
        f"   第二次访问（20秒）: 浏览次数{interest1.view_count}, 平均时长{interest1.avg_duration}s, 评分{interest1.interest_score} {status2}")

    # 测试3：测试get_interest_level函数
    print("\n3. 测试get_interest_level函数：")
    level_cases = [
        (95, "非常感兴趣"),
        (80, "非常感兴趣"),
        (79, "比较感兴趣"),
        (60, "比较感兴趣"),
        (59, "一般感兴趣"),
        (40, "一般感兴趣"),
        (39, "不太感兴趣"),
        (20, "不太感兴趣"),
        (19, "不感兴趣"),
        (0, "不感兴趣"),
    ]
    for score, expected_level in level_cases:
        actual_level = get_interest_level(score)
        status = "✅ 成功" if actual_level == expected_level else f"❌ 失败 (预期:{expected_level}, 实际:{actual_level})"
        print(f"   评分{score}: 等级'{actual_level}' {status}")

    print("\n=== 测试完成 ===")


# 执行测试
if __name__ == "__main__":
    test_interest_functions()