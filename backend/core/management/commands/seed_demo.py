import os
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.contrib.auth.hashers import make_password
from core.models import User, ScenicSpot, TripPlan, TripItem, TravelNote, Comment
from core.services import import_csv, notify

class Command(BaseCommand):
    help = 'Idempotently create clearly labelled demonstration data; password from DEMO_PASSWORD.'
    def add_arguments(self, parser):
        parser.add_argument('--password', default='')

    @transaction.atomic
    def handle(self, *args, **options):
        password = options['password'] or os.getenv('DEMO_PASSWORD')
        if not password:
            raise CommandError('Set DEMO_PASSWORD in .env or pass --password')
        result = import_csv((Path(__file__).resolve().parents[4] / 'database' / 'demo_spots.csv').read_bytes())
        users = []
        for name, role in [('admin', 'admin'), ('xiaoqing', 'user'), ('chenyu', 'user')]:
            user, created = User.objects.get_or_create(username=name, defaults={'role': role, 'email': name + '@example.com', 'security_question': '你最喜欢的旅行城市是？', 'security_answer': make_password('杭州')})
            if created:
                user.set_password(password)
                user.save()
            users.append(user)
        admin, owner, collaborator = users
        for title, days, public in [('杭州周末慢行', 2, True), ('成都熊猫与美食之旅', 2, False), ('江南园林散步', 3, True), ('一起去看海', 2, True)]:
            trip, created = TripPlan.objects.get_or_create(title=title, owner=owner, defaults={'days': days, 'is_public': public})
            if created:
                trip.collaborators.add(collaborator)
                TripItem.objects.create(trip=trip, day_number=1, custom_title='当地交通', category='transport', estimated_cost=80, note='演示：两位成员的交通总预算')
                TripItem.objects.create(trip=trip, day_number=2, custom_title='分享一顿晚餐', category='food', estimated_cost=200)
                notify(collaborator, owner, 'invite', f'邀请你参与《{title}》', f'/trips/{trip.id}')
        for index, spot in enumerate(ScenicSpot.objects.all()[:10]):
            note, created = TravelNote.objects.get_or_create(title=f'{spot.name} · 把晴天写进旅程', author=owner if index % 2 else collaborator, defaults={'spot': spot, 'cover_image': '/landscape.svg', 'content': f'# 在{spot.name}，慢下来\n\n这是一篇用于课程演示的旅行手记。\n\n## 行前准备\n\n- 核对开放与预约信息\n- 预留交通与用餐时间\n- 将灵感加入你的路书\n\n![晴空山水](/landscape.svg)\n\n费用和评分为演示数据，出行请查看官方信息。', 'visibility': 'private' if index == 9 else 'public'})
            if created:
                comment = Comment.objects.create(note=note, author=owner, content='把喜欢的风景，慢慢安排进下一次旅行。')
                Comment.objects.create(note=note, author=collaborator, parent=comment, reply_to=owner, content='一起出发！')
        self.stdout.write(self.style.SUCCESS(f'Demo data ready: {result}; accounts: admin, xiaoqing, chenyu. Existing passwords unchanged.'))
