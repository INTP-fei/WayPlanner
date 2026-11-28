import csv
import io
import re
from decimal import Decimal, InvalidOperation
from .models import ScenicSpot, Notification


def notify(recipient, sender, kind, message, target):
    if recipient and recipient.id != sender.id:
        Notification.objects.create(recipient=recipient, sender=sender, type=kind, message=message[:300], target_path=target)


def import_csv(raw, update_existing=False):
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = raw.decode('gbk')
    report = {'created': 0, 'updated': 0, 'skipped': 0, 'failed': 0, 'errors': []}
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or not {'name', 'city', 'province'}.issubset(reader.fieldnames):
        raise ValueError('CSV 必须包含 name,city,province 列')
    for number, row in enumerate(reader, 2):
        try:
            name, city, province = [str(row.get(x) or '').strip() for x in ['name', 'city', 'province']]
            if not name or not city or not province or len(name) > 150 or len(city) > 40 or len(province) > 30:
                raise ValueError('名称、省份或城市缺失或过长')
            price = re.search(r'\d+(?:\.\d+)?', row.get('reference_price') or '')
            if re.search(r'-\s*\d', row.get('reference_price') or ''):
                raise ValueError('金额不能为负数')
            amount = Decimal(price.group() if price else '0').quantize(Decimal('.01'))
            rating = float(row.get('rating') or 0)
            if not 0 <= rating <= 5 or amount > Decimal('9999999999.99'):
                raise ValueError('评分或金额超出范围')
            level = row.get('level') if row.get('level') in ['5A', '4A'] else '其他'
            tags = row.get('tags') or ('自然山水' if re.search('山|湖|瀑', name) else '历史人文' if re.search('寺|宫|古镇', name) else '城市漫游')
            defaults = {'province': province, 'level': level, 'tags': tags[:200], 'rating': rating, 'reference_price': amount, 'description': row.get('description') or '', 'cover_image': row.get('cover_image') or '/landscape.svg'}
            if update_existing:
                _, created = ScenicSpot.objects.update_or_create(name=name, city=city, defaults=defaults)
                report['created' if created else 'updated'] += 1
            else:
                _, created = ScenicSpot.objects.get_or_create(name=name, city=city, defaults=defaults)
                report['created' if created else 'skipped'] += 1
        except (ValueError, InvalidOperation) as exc:
            report['failed'] += 1
            if len(report['errors']) < 30:
                report['errors'].append(f'第 {number} 行：{exc}')
    return report
