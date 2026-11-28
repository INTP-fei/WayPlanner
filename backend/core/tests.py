import io
from decimal import Decimal
from unittest.mock import patch
from django.test import TestCase, override_settings
from django.contrib.auth.hashers import make_password
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from PIL import Image
from openpyxl import load_workbook
from .models import User, ScenicSpot, TripPlan, TripItem, TravelNote, Comment, Notification
from .serializers import TripSerializer
from .parser import parse_guide
from .services import import_csv


class WayPlannerTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = User.objects.create_user(username='alice', password='Travel-test-38!', security_question='城市？', security_answer=make_password('杭州'))
        cls.b = User.objects.create_user(username='bob', password='Travel-test-38!')
        cls.c = User.objects.create_user(username='carol', password='Travel-test-38!')
        cls.admin = User.objects.create_user(username='admin', password='Travel-test-38!', role='admin')
        cls.spot = ScenicSpot.objects.create(name='杭州西湖', province='浙江', city='杭州')
        cls.trip = TripPlan.objects.create(title='私密计划', owner=cls.a, days=2)
        cls.trip.collaborators.add(cls.b)
        cls.note = TravelNote.objects.create(title='私密游记', content='仅自己阅读', author=cls.a, visibility='private')

    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(self.a)

    def payload(self, response):
        return response.json()['data']

    def test_register_cannot_choose_admin(self):
        self.client.force_authenticate(None)
        r = self.client.post('/api/auth/register/', {'username':'newperson','password':'Trip-new-389!','confirm_password':'Trip-new-389!','security_question':'城市','security_answer':' 杭州 ','role':'admin'}, format='json')
        self.assertEqual(r.status_code, 201)
        user = User.objects.get(username='newperson')
        self.assertEqual(user.role, 'user')
        self.assertNotEqual(user.security_answer, '杭州')
        self.assertNotIn('security_answer', self.client.get('/api/me/').json())

    def test_login_logout_refresh(self):
        self.client.force_authenticate(None)
        login = self.client.post('/api/auth/login/', {'username':'alice','password':'Travel-test-38!'}, format='json')
        self.assertEqual(login.status_code, 200)
        tokens = self.payload(login)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + tokens['access'])
        self.assertEqual(self.client.get('/api/me/').status_code, 200)
        self.assertEqual(self.client.post('/api/auth/logout/', {'refresh':tokens['refresh']}, format='json').status_code, 200)
        self.assertEqual(self.client.post('/api/auth/refresh/', {'refresh':tokens['refresh']}, format='json').status_code, 401)

    def test_password_change_revokes_access(self):
        self.client.force_authenticate(None)
        tokens = self.payload(self.client.post('/api/auth/login/', {'username':'alice','password':'Travel-test-38!'},format='json'))
        self.client.credentials(HTTP_AUTHORIZATION='Bearer '+tokens['access'])
        r=self.client.post('/api/me/password/',{'old_password':'Travel-test-38!','new_password':'Replaced-48-trip!'},format='json')
        self.assertEqual(r.status_code,200)
        self.assertEqual(self.client.get('/api/me/').status_code,401)

    def test_recover_checks_hash(self):
        self.client.force_authenticate(None)
        r=self.client.post('/api/auth/recover/',{'username':'alice','security_answer':'错误','new_password':'Replaced-48-trip!'},format='json')
        self.assertEqual(r.status_code,400)
        r=self.client.post('/api/auth/recover/',{'username':'alice','security_answer':' 杭 州 ','new_password':'Replaced-48-trip!'},format='json')
        self.assertEqual(r.status_code,200)
        self.a.refresh_from_db()
        self.assertTrue(self.a.check_password('Replaced-48-trip!'))

    def test_disabled_token_rejected(self):
        token=str(RefreshToken.for_user(self.a).access_token)
        self.a.is_active=False;self.a.save()
        self.client.force_authenticate(None)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer '+token)
        self.assertEqual(self.client.get('/api/me/').status_code,401)

    def test_admin_protected(self):
        self.assertEqual(self.client.get('/api/admin/users/').status_code,403)
        self.assertEqual(self.client.post('/api/spots/',{'name':'越权'},format='json').status_code,403)
        self.client.force_authenticate(self.admin)
        r=self.client.patch(f'/api/admin/users/{self.admin.id}/',{'role':'user'},format='json')
        self.assertEqual(r.status_code,400)

    def test_profile_cannot_elevate(self):
        self.client.patch('/api/me/',{'role':'admin','is_active':False},format='json')
        self.a.refresh_from_db();self.assertEqual(self.a.role,'user');self.assertTrue(self.a.is_active)

    def test_private_resource_permissions(self):
        self.client.force_authenticate(self.c)
        for url in [f'/api/trips/{self.trip.id}/',f'/api/trips/{self.trip.id}/export/',f'/api/notes/{self.note.id}/',f'/api/comments/?note={self.note.id}',f'/api/comments/?trip={self.trip.id}']:
            self.assertEqual(self.client.get(url).status_code,403,url)
        self.assertEqual(self.payload(self.client.get('/api/notes/'))['count'],0)

    def test_public_read_not_write(self):
        self.trip.is_public=True;self.trip.save()
        self.client.force_authenticate(self.c)
        self.assertEqual(self.client.get(f'/api/trips/{self.trip.id}/').status_code,200)
        self.assertEqual(self.client.patch(f'/api/trips/{self.trip.id}/',{'title':'bad'},format='json').status_code,403)
        self.assertEqual(self.client.post('/api/comments/',{'trip':self.trip.id,'content':'bad'},format='json').status_code,403)

    def test_three_entity_crud(self):
        self.client.force_authenticate(self.admin)
        response=self.client.post('/api/spots/',{'name':'测试景区','city':'测试市','province':'测试省'},format='json')
        self.assertEqual(response.status_code,201)
        spot=self.payload(response)
        self.assertEqual(self.client.get(f'/api/spots/{spot["id"]}/').status_code,200)
        self.assertEqual(self.client.patch(f'/api/spots/{spot["id"]}/',{'description':'updated'},format='json').status_code,200)
        self.assertIn(self.client.delete(f'/api/spots/{spot["id"]}/').status_code,[200,204])
        for endpoint, data in [('trips',{'title':'新计划','days':1}),('notes',{'title':'新游记','content':'Markdown 正文'})]:
            result=self.client.post(f'/api/{endpoint}/',data,format='json')
            self.assertEqual(result.status_code,201)
            pk=self.payload(result)['id']
            self.assertEqual(self.client.get(f'/api/{endpoint}/{pk}/').status_code,200)
            self.assertEqual(self.client.patch(f'/api/{endpoint}/{pk}/',{'title':'已修改'},format='json').status_code,200)
            self.assertIn(self.client.delete(f'/api/{endpoint}/{pk}/').status_code,[200,204])

    def test_budget_and_day_validation(self):
        url=f'/api/trips/{self.trip.id}/items/'
        self.assertEqual(self.client.post(url,{'day_number':3,'custom_title':'超出'},format='json').status_code,400)
        self.assertEqual(self.client.post(url,{'day_number':1,'custom_title':'负数','estimated_cost':-1},format='json').status_code,400)
        r=self.client.post(url,{'day_number':2,'custom_title':'交通','category':'transport','estimated_cost':'105.01'},format='json')
        self.assertEqual(r.status_code,201)
        budget=self.payload(self.client.get(f'/api/trips/{self.trip.id}/'))['budget']
        self.assertEqual(budget['total_cost'],'105.01');self.assertEqual(budget['per_person_cost'],'52.51')
        self.assertEqual(self.client.patch(f'/api/trips/{self.trip.id}/',{'days':1},format='json').status_code,400)

    def test_create_without_days_and_extend_as_planning(self):
        response = self.client.post('/api/trips/', {'title': '天数未确定'}, format='json')
        self.assertEqual(response.status_code, 201)
        trip = self.payload(response)
        self.assertEqual(trip['days'], 1)
        url = f'/api/trips/{trip["id"]}/days/'
        self.assertEqual(self.payload(self.client.post(url))['days'], 2)
        trip_obj = TripPlan.objects.get(pk=trip['id'])
        trip_obj.collaborators.add(self.b)
        self.client.force_authenticate(self.b)
        self.assertEqual(self.payload(self.client.post(url))['days'], 3)
        r = self.client.post(f'/api/trips/{trip["id"]}/items/', {'day_number': 3, 'custom_title': '后来决定的行程', 'estimated_cost': '90'}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.client.delete(url).status_code, 400)
        self.assertTrue(TripItem.objects.filter(trip=trip_obj, day_number=3).exists())
        self.assertEqual(self.payload(self.client.get(f'/api/trips/{trip["id"]}/'))['budget']['total_cost'], '90.00')

    def test_day_changes_require_membership_and_respect_limit(self):
        self.trip.is_public = True
        self.trip.save()
        url = f'/api/trips/{self.trip.id}/days/'
        self.client.force_authenticate(self.c)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_authenticate(self.a)
        self.trip.days = 30
        self.trip.save()
        self.assertEqual(self.client.post(url).status_code, 400)
        self.trip.refresh_from_db()
        self.assertEqual(self.trip.days, 30)

    def test_remove_only_empty_last_day_and_preserve_one(self):
        TripItem.objects.create(trip=self.trip, day_number=1, custom_title='保留事项', estimated_cost=35)
        url = f'/api/trips/{self.trip.id}/days/'
        result = self.payload(self.client.delete(url))
        self.assertEqual(result['days'], 1)
        self.assertEqual(result['budget']['total_cost'], '35.00')
        self.assertEqual(self.client.delete(url).status_code, 400)
        self.assertEqual(TripItem.objects.filter(trip=self.trip).count(), 1)

    def test_invitation_and_member_edit(self):
        r=self.client.post(f'/api/trips/{self.trip.id}/invite/',{'username':'carol'},format='json')
        self.assertEqual(r.status_code,200)
        self.assertTrue(Notification.objects.filter(recipient=self.c,type='invite').exists())
        self.assertEqual(self.client.post(f'/api/trips/{self.trip.id}/invite/',{'username':'carol'},format='json').status_code,400)
        self.client.force_authenticate(self.c)
        self.assertEqual(self.client.post(f'/api/trips/{self.trip.id}/items/',{'day_number':1,'custom_title':'协作'},format='json').status_code,201)
        self.assertEqual(self.client.delete(f'/api/trips/{self.trip.id}/').status_code,403)

    def test_parse_differs_and_transaction_rolls_back(self):
        first=self.payload(self.client.post('/api/trips/parse/',{'text':'Day 1：杭州西湖免费，地铁交通20元。'},format='json'))
        second=self.payload(self.client.post('/api/trips/parse/',{'text':'第二天：午餐吃火锅人均100元。'},format='json'))
        self.assertNotEqual(first['items'],second['items'])
        self.assertEqual(second['items'][0]['estimated_cost'],'0.00')
        before=TripPlan.objects.count()
        r=self.client.post('/api/trips/create-parsed/',{'title':'事务测试','days':1,'items':[{'day_number':1,'custom_title':'有效'},{'day_number':2,'custom_title':'错误'}]},format='json')
        self.assertEqual(r.status_code,400);self.assertEqual(TripPlan.objects.count(),before)
        r=self.client.post('/api/trips/create-parsed/',{'title':'解析保存','days':1,'items':first['items']},format='json')
        self.assertEqual(r.status_code,201)
        self.assertEqual(len(self.payload(r)['items']),len(first['items']))

    @patch.dict('os.environ',{'AI_BASE_URL':'https://invalid.example/v1','AI_API_KEY':'test','AI_MODEL':'test'})
    @patch('urllib.request.urlopen',side_effect=TimeoutError)
    def test_ai_timeout_fallback(self,mock):
        self.assertEqual(parse_guide('第一天：杭州西湖免费，交通20元。')['source'],'local')

    def test_comment_constraints_notifications(self):
        self.assertEqual(self.client.post('/api/comments/',{'note':self.note.id,'spot':self.spot.id,'content':'多目标'},format='json').status_code,400)
        r=self.client.post('/api/comments/',{'note':self.note.id,'content':'自己评论'},format='json')
        self.assertEqual(r.status_code,201);self.assertEqual(Notification.objects.count(),0)
        parent=self.payload(r)['id']
        self.assertEqual(self.client.post('/api/comments/',{'spot':self.spot.id,'parent':parent,'content':'跨目标'},format='json').status_code,400)
        self.client.force_authenticate(self.b)
        r=self.client.post('/api/comments/',{'trip':self.trip.id,'content':'队友发言'},format='json')
        self.assertEqual(r.status_code,201)
        self.assertTrue(Notification.objects.filter(recipient=self.a).exists())
        self.assertFalse(Notification.objects.filter(recipient=self.b).exists())

    def test_notification_ownership(self):
        notification=Notification.objects.create(recipient=self.b,sender=self.a,type='system',message='test',target_path='/')
        self.assertEqual(self.client.post(f'/api/notifications/{notification.id}/read/').status_code,404)
        self.assertEqual(self.payload(self.client.get('/api/notifications/unread-count/'))['count'],0)

    def test_toggle_and_self_notification(self):
        self.note.visibility='public';self.note.save()
        self.client.post(f'/api/notes/{self.note.id}/like/')
        self.assertEqual(Notification.objects.count(),0)
        self.client.force_authenticate(self.b)
        self.client.post(f'/api/notes/{self.note.id}/like/')
        self.assertEqual(Notification.objects.count(),1)
        r=self.client.post(f'/api/notes/{self.note.id}/like/')
        self.assertFalse(self.payload(r)['is_liked']);self.assertEqual(Notification.objects.count(),1)

    def test_upload_content_validation(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        bad=SimpleUploadedFile('x.jpg',b'not an image',content_type='image/jpeg')
        self.assertEqual(self.client.post('/api/upload/image/',{'file':bad},format='multipart').status_code,400)
        output=io.BytesIO();Image.new('RGB',(10,10),'blue').save(output,format='PNG')
        good=SimpleUploadedFile('x.png',output.getvalue(),content_type='image/png')
        with self.settings(MEDIA_ROOT=__import__('tempfile').mkdtemp()):
            r=self.client.post('/api/upload/image/',{'file':good},format='multipart')
            self.assertEqual(r.status_code,201)

    def test_csv_idempotent_and_dirty_price(self):
        raw='name,city,province,reference_price\n测试景区,测试市,浙江,￥80起\n免费景区,测试市,浙江,免费\n'.encode('gbk')
        report=import_csv(raw);self.assertEqual(report['created'],2)
        report=import_csv(raw);self.assertEqual(report['skipped'],2)
        self.assertEqual(ScenicSpot.objects.get(name='测试景区').reference_price,Decimal('80'))

    def test_export_empty_formula_and_deleted_spot(self):
        r=self.client.get(f'/api/trips/{self.trip.id}/export/')
        self.assertEqual(r.status_code,200);self.assertIn("filename*=UTF-8''",r['Content-Disposition'])
        self.assertEqual(load_workbook(io.BytesIO(r.content)).active['A2'].value,'天数')
        item=TripItem.objects.create(trip=self.trip,spot=self.spot,custom_title='=1+1',estimated_cost=20)
        self.spot.delete();item.refresh_from_db();self.assertIsNone(item.spot)
        r=self.client.get(f'/api/trips/{self.trip.id}/export/')
        self.assertTrue(load_workbook(io.BytesIO(r.content)).active['B3'].value.startswith("'="))
