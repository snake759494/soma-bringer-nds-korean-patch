import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import read_translations,ROOT
prefix={
'ショート':'쇼트','ブロード':'브로드','アイアン':'아이언','シルバー':'실버','ギルド':'길드','ベリル':'베릴','ガイア':'가이아','クォーツ':'쿼츠','エルヴン':'엘븐','スフィア':'스피어','シャドウ':'섀도','デビル':'데빌','クレスト':'크레스트','ルーン':'룬','ショック':'쇼크','エーテル':'에테르','レーザー':'레이저','ラージ':'라지','ウッド':'우드','ブロンズ':'브론즈','レザー':'레더','シルク':'실크','バトル':'배틀','チェーン':'체인','スチール':'스틸','プレート':'플레이트','ミスリル':'미스릴','ゴールド':'골드','ヘヴィ':'헤비','ブラック':'블랙','マジカル':'매지컬','ムーン':'문','ダーク':'다크','セイント':'세인트','ナイト':'나이트','ニードル':'니들','クロス':'크로스','スパイク':'스파이크','レイジング':'레이징','ストライク':'스트라이크','ブラッド':'블러드','クリムゾン':'크림슨','ライト':'라이트','ブルー':'블루','レッド':'레드','フロスト':'프로스트'}
suffix={'ソード':'소드','タバール':'타바르','メイス':'메이스','ブレード':'블레이드','アックス':'액스','ハンマー':'해머','スピア':'스피어','ランス':'랜스','エッジ':'에지','ホーク':'호크','ナックル':'너클','カタール':'카타르','クロー':'클로','ボウ':'보','ガン':'건','ロッド':'로드','ワンド':'완드','ポール':'폴','スタッフ':'스태프','シールド':'실드','ハット':'햇','キャップ':'캡','ヘルム':'헬름','フェイス':'페이스','クラウン':'크라운','マスク':'마스크','フード':'후드','ティアラ':'티아라','ベスト':'베스트','メイル':'메일','アーマー':'아머','グローブ':'글러브','アーム':'암','ガーダー':'가더','ブーツ':'부츠','グリーブ':'그리브','レギンス':'레깅스'}
# These exact compound names are manually defined from the game's equipment vocabulary.
rows=json.loads((ROOT/'work/database_strings.json').read_text(encoding='utf8'));existing=read_translations(excluded={'database_regular_names.tsv'});out={}
for row in rows:
 t=row['ja']
 if t in existing:continue
 for a,ka in prefix.items():
  if t.startswith(a) and t[len(a):] in suffix:out[t]=ka+' '+suffix[t[len(a):]];break
 for a,ka in suffix.items():
  if t=='勇者の'+{'ソード':'剣','タバール':'斧','メイス':'戦棍','ブレード':'大剣','アックス':'大斧','ハンマー':'大槌','スピア':'槍','エッジ':'短剣','ナックル':'怒り','ボウ':'弓','ガン':'銃','ロッド':'杖','ポール':'棍棒','シールド':'盾'}.get(a,'__'):
   ko={'ソード':'검','タバール':'도끼','メイス':'전투 곤봉','ブレード':'대검','アックス':'대도끼','ハンマー':'대망치','スピア':'창','エッジ':'단검','ナックル':'분노','ボウ':'활','ガン':'총','ロッド':'지팡이','ポール':'곤봉','シールド':'방패'}[a];out[t]='용사의 '+ko
(ROOT/'translation/database_regular_names.tsv').write_text('\n'.join(a+'\t'+b for a,b in sorted(out.items()))+'\n',encoding='utf8')
(ROOT/'translation/database_name_terms.json').write_text(json.dumps({'prefixes':prefix,'suffixes':suffix},ensure_ascii=False,indent=2),encoding='utf8');print('authored compound names',len(out))
