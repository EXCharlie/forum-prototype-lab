import base64
import os
import sys
from datetime import datetime, timezone, timedelta

# 确保导入同目录下的模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import engine, SessionLocal, Base
from models import (
    User, UserFollow, UserBlock, DirectMessage, Notification,
    MediaAsset, Post, Comment, PostLike, PostBookmark, PostShare,
    PostReport, CommentLike, UserOnlineStatus, PostType, PostStatus, NotificationType
)
from auth import get_password_hash

def current_time_offset(minutes=0):
    return datetime.now(timezone.utc) + timedelta(minutes=minutes)

# 生成一个轻量漂亮的 SVG Base64 图片
def create_sample_svg_base64(title, bg_color="#3b82f6", subtitle=""):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="600" height="400" viewBox="0 0 600 400">
      <defs>
        <linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" style="stop-color:{bg_color};stop-opacity:1" />
          <stop offset="100%" style="stop-color:#1e1b4b;stop-opacity:1" />
        </linearGradient>
      </defs>
      <rect width="600" height="400" fill="url(#grad)" rx="16"/>
      <circle cx="500" cy="80" r="40" fill="#fef08a" opacity="0.8" />
      <path d="M 0 350 Q 150 280 300 330 T 600 310 L 600 400 L 0 400 Z" fill="#0f172a" opacity="0.6"/>
      <path d="M 0 370 Q 200 320 400 360 T 600 350 L 600 400 L 0 400 Z" fill="#020617"/>
      <text x="50" y="180" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto" font-size="32" font-weight="bold" fill="#ffffff">{title}</text>
      <text x="50" y="220" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto" font-size="18" fill="#cbd5e1">{subtitle}</text>
      <text x="50" y="360" font-family="monospace" font-size="14" fill="#94a3b8">Campus Forum V2.0 • Sample Image</text>
    </svg>'''
    b64 = base64.b64encode(svg.encode("utf-8")).decode("utf-8")
    return f"data:image/svg+xml;base64,{b64}"

def seed():
    print("🌱 正在连接数据库并准备写入模拟数据...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        print("🧹 清理现有数据以保证测试数据纯净...")
        db.query(CommentLike).delete()
        db.query(PostReport).delete()
        db.query(PostShare).delete()
        db.query(PostBookmark).delete()
        db.query(PostLike).delete()
        db.query(Comment).delete()
        db.query(MediaAsset).delete()
        db.query(Post).delete()
        db.query(Notification).delete()
        db.query(DirectMessage).delete()
        db.query(UserBlock).delete()
        db.query(UserFollow).delete()
        db.query(User).delete()
        db.commit()

        print("👤 1. 创建管理员与测试用户账号...")
        # 1.1 管理员账号
        admin = User(
            username="admin",
            hashed_password=get_password_hash("admin123"),
            nickname="🛡️ 社区合规管理员",
            bio="校园生活论坛官方安全与合规管理团队",
            is_admin=True,
            online_status=UserOnlineStatus.ONLINE,
            extra_profile={"department": "学生处网络中心", "badge": "Official Admin"}
        )

        # 1.2 小爱（摄影达人）
        alice = User(
            username="alice",
            hashed_password=get_password_hash("123456"),
            nickname="爱摄影的小爱",
            bio="常驻图书馆与樱花林，喜欢胶片摄影与秋天~ 📸",
            is_admin=False,
            online_status=UserOnlineStatus.ONLINE,
            extra_profile={"constellation": "双鱼座", "hobby": "胶片摄影、户外露营、民谣", "mbti": "INFP"}
        )

        # 1.3 阿博（计算机系学霸）
        bob = User(
            username="bob",
            hashed_password=get_password_hash("123456"),
            nickname="学霸阿博",
            bio="计算机科学系大三，正在复习高数考研与刷算法 💻",
            is_admin=False,
            online_status=UserOnlineStatus.ONLINE,
            extra_profile={"constellation": "天蝎座", "hobby": "算法竞赛、羽毛球、科幻电影", "mbti": "INTJ"}
        )

        # 1.4 查理（吉他社社长）
        charlie = User(
            username="charlie",
            hashed_password=get_password_hash("123456"),
            nickname="查理同学",
            bio="吉他社社长，周末经常在北区操场草坪路演 🎸",
            is_admin=False,
            online_status=UserOnlineStatus.ONLINE,
            extra_profile={"constellation": "狮子座", "hobby": "电吉他、摇滚乐、滑板", "mbti": "ENFP"}
        )

        db.add_all([admin, alice, bob, charlie])
        db.commit()
        db.refresh(admin)
        db.refresh(alice)
        db.refresh(bob)
        db.refresh(charlie)

        print(f"   ✅ 已创建账号: admin(ID:{admin.id}), alice(ID:{alice.id}), bob(ID:{bob.id}), charlie(ID:{charlie.id})")

        # 2. 建立关注关系
        print("🤝 2. 创建关注关系...")
        follows = [
            UserFollow(follower_id=bob.id, following_id=alice.id),      # Bob 关注 Alice
            UserFollow(follower_id=charlie.id, following_id=alice.id),  # Charlie 关注 Alice
            UserFollow(follower_id=charlie.id, following_id=bob.id),    # Charlie 关注 Bob
            UserFollow(follower_id=alice.id, following_id=bob.id),      # Alice 关注 Bob
        ]
        db.add_all(follows)
        db.commit()

        # 3. 创建帖子
        print("📝 3. 创建测试帖子...")
        # 3.1 帖子 1：小爱的秋日摄影帖（含2张模拟Base64图片）
        post1 = Post(
            author_id=alice.id,
            post_type=PostType.NORMAL,
            title="【秋日限定】傍晚图书馆外的落日与金黄银杏 🍂",
            content="今天五点从图书馆二楼自习室出来，一抬头被夕阳惊艳到了！\n整条银杏大道全被染成了金黄色。随手用相机直出了两张，给大家分享这份晚秋的浪漫与温柔～",
            tags=["校园摄影", "落日余晖", "银杏季", "日常治愈"],
            status=PostStatus.PUBLIC,
            created_at=current_time_offset(minutes=-120)
        )
        db.add(post1)
        db.commit()
        db.refresh(post1)

        # 为帖子1添加2张图片资产
        img1_data = create_sample_svg_base64("图书馆金色夕阳", "#f97316", "Golden Hour at Campus Library")
        img2_data = create_sample_svg_base64("银杏大道落叶", "#eab308", "Ginkgo Avenue in Autumn")
        media1 = MediaAsset(
            owner_id=alice.id,
            post_id=post1.id,
            media_type="image",
            base64_data=img1_data,
            file_size_kb=round(len(img1_data) / 1024, 2)
        )
        media2 = MediaAsset(
            owner_id=alice.id,
            post_id=post1.id,
            media_type="image",
            base64_data=img2_data,
            file_size_kb=round(len(img2_data) / 1024, 2)
        )
        db.add_all([media1, media2])

        # 3.2 帖子 2：阿博的期末自习投票帖
        post2 = Post(
            author_id=bob.id,
            post_type=PostType.NORMAL,
            title="【期末/考研】大家平时都偏好在哪个自习室学习？",
            content="总图最近人满为患，早起抢座位太难了。想问问大家平时都在哪里自习效率最高？投个票看看哪里的氛围最适合深度思考！",
            tags=["期末周", "考研备战", "自习讨论"],
            extra_data={
                "poll": {
                    "question": "你效率最高的自习地点是？",
                    "options": ["总图五楼无声区", "院系专属自习室", "宿舍拉帘闭关", "校外咖啡馆"],
                    "votes": [24, 15, 18, 6],
                    "voters": {str(alice.id): 0, str(bob.id): 1}
                }
            },
            status=PostStatus.PUBLIC,
            created_at=current_time_offset(minutes=-60)
        )
        db.add(post2)

        # 3.3 帖子 3：查理发布的违规广告帖（用于测试管理员审核下架与举报流程）
        post3 = Post(
            author_id=charlie.id,
            post_type=PostType.NORMAL,
            title="【违规广告测试帖】专业代写各类期末作业、课设程序",
            content="代写计算机课设、高数作业、代做大作业，包过高分，需要的同学加私聊详谈...",
            tags=["课设", "作业求助"],
            status=PostStatus.PUBLIC,
            created_at=current_time_offset(minutes=-30)
        )
        db.add(post3)
        db.commit()
        db.refresh(post3)

        # 3.4 针对帖子3添加一条由 Bob 发起的待处理举报（方便管理员测试后台！）
        report = PostReport(
            user_id=bob.id,
            post_id=post3.id,
            reason="含有代写代考、学术不端广告信息",
            status="pending"
        )
        db.add(report)
        db.commit()

        # 4. 创建点赞与收藏
        print("❤️ 4. 模拟点赞与收藏...")
        likes = [
            PostLike(user_id=bob.id, post_id=post1.id),
            PostLike(user_id=charlie.id, post_id=post1.id),
            PostLike(user_id=alice.id, post_id=post2.id),
        ]
        bookmarks = [
            PostBookmark(user_id=bob.id, post_id=post1.id)
        ]
        db.add_all(likes + bookmarks)
        db.commit()

        # 5. 模拟抖音风格多级评论
        print("💬 5. 创建多级嵌套评论互动...")
        # 5.1 Bob 在小爱帖子下一级评论
        c1 = Comment(
            post_id=post1.id,
            user_id=bob.id,
            content_text="这光线处理得太绝了！请问是用哪款镜头拍的？色彩好通透！",
            created_at=current_time_offset(minutes=-100)
        )
        db.add(c1)
        db.commit()
        db.refresh(c1)

        # 5.2 小爱回复 Bob（二级评论）
        c1_reply = Comment(
            post_id=post1.id,
            user_id=alice.id,
            parent_id=c1.id,
            reply_to_user_id=bob.id,
            content_text="谢谢阿博！用的是 35mm f/1.4 定焦头，秋天的傍晚光线柔和，直出就很舒服～",
            created_at=current_time_offset(minutes=-90)
        )
        db.add(c1_reply)

        # 5.3 Charlie 在小爱帖子下一级评论
        c2 = Comment(
            post_id=post1.id,
            user_id=charlie.id,
            content_text="第二张银杏大道的构图太赞了！求原图当手机壁纸可以吗？🎵",
            created_at=current_time_offset(minutes=-80)
        )
        db.add(c2)
        db.commit()
        db.refresh(c2)

        # 5.4 小爱回复 Charlie
        c2_reply = Comment(
            post_id=post1.id,
            user_id=alice.id,
            parent_id=c2.id,
            reply_to_user_id=charlie.id,
            content_text="好呀，我待会私信发你无损原图！",
            created_at=current_time_offset(minutes=-70)
        )
        db.add(c2_reply)

        # 5.5 Charlie 点赞 Bob 的评论
        db.add(CommentLike(user_id=charlie.id, comment_id=c1.id))
        db.commit()

        # 6. 模拟私信与通知
        print("✉️ 6. 模拟私信会话与系统通知...")
        # Charlie 私信 Alice
        m1 = DirectMessage(
            sender_id=charlie.id,
            receiver_id=alice.id,
            content_text="小爱同学，周末操场草坪吉他路演有空来听吗？有热奶茶喝哦！🎸",
            is_read=False,
            created_at=current_time_offset(minutes=-45)
        )
        db.add(m1)

        # Alice 的未读通知
        n1 = Notification(
            recipient_id=alice.id,
            sender_id=bob.id,
            notif_type=NotificationType.LIKE,
            title="收到新点赞",
            content="学霸阿博 赞了你的帖子《【秋日限定】傍晚图书馆外的落日与金黄银杏 🍂》",
            post_id=post1.id,
            is_read=False,
            created_at=current_time_offset(minutes=-100)
        )
        n2 = Notification(
            recipient_id=alice.id,
            sender_id=bob.id,
            notif_type=NotificationType.COMMENT,
            title="收到新评论",
            content="学霸阿博 评论了你的帖子：这光线处理得太绝了！请问是用哪款镜头拍的？",
            post_id=post1.id,
            is_read=False,
            created_at=current_time_offset(minutes=-99)
        )
        db.add_all([n1, n2])
        db.commit()

        print("🎉 全部模拟测试数据填充完毕！")

    finally:
        db.close()

if __name__ == "__main__":
    seed()
