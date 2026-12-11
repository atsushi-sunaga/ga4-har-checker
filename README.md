# GA4 HAR Checker v1.0.0

Chrome DevToolsなどで保存したHARのうち、対応するGoogle Analytics 4の送信要求を配信先・イベント名別に集計し、短時間の反復候補やHTTP応答を確認する無料のローカル分析ツールです。

![ブラウザ版・架空HARを読み込んだ実際の結果画面](docs/ogp-ashiato-0725da09b197.png)

ブラウザ版はASHIATO参考のUI、青グラデーションヘッダー、同梱Webフォントによる表示に更新しています。解析機能・架空サンプルの結果は従来どおりです。固定配布版v1.0.0のZIPと当時の検証資料は変更していません。ブラウザ版のフォントはSIL Open Font License 1.1に従い、[利用条件](assets/fonts/OFL.txt)をソースとは別に保管しています。

[ブラウザで試す](https://atsushi-sunaga.github.io/ga4-har-checker/) ｜ [固定版v1.0.0のZIPを取得](https://raw.githubusercontent.com/atsushi-sunaga/ga4-har-checker/3a3fad92e6d0a6d76dc5cea0fea6915d013579ed/release.zip)

[承認済み固定版のソースと検証記録](https://github.com/atsushi-sunaga/ga4-har-checker/tree/3a3fad92e6d0a6d76dc5cea0fea6915d013579ed)

## 使い方
1. 上記のブラウザ版を開くか、固定版の配布ZIPを展開して index.html をブラウザで開きます。利用に追加ライブラリやサーバーは不要です。
2. 最初は「架空サンプルを試す」で画面を確認してください。
3. 自分が検証を許可されたサイトについてChrome DevToolsのNetworkで対象の操作を記録します。必要に応じてログを保持し、検証開始前に無関係なログを消してください。
4. HAR（サニタイズ済み）としてエクスポートし、このツールのファイル欄で読み込みます。UTF-8、20 MiB以下、20,000要求以下。
5. 判定間隔を0.1〜10秒で選び、反復候補・HTTP応答・判定材料不足を確認します。証跡の番号はHARの log.entries 配列の1始まりの順番です。
6. 集計CSVを保存し、Tag Assistant・DebugView・実際の操作記録と照合してください。CSVは全集計行を保存し、判定間隔と未解析件数も含みます。

## プライバシー
サニタイズ済みHARにもURLやパラメータ等の機密情報が残る場合があります。HARそのものは共有しないでください。このツールはHARをサーバーへ送信せず、ファイルをブラウザのメモリ内で解析します。取得したHARの生データを記録する処理・外部API・解析タグはありません。測定IDは登場順のStream別名に置き換え、クライアントID・セッションID・ページURL・ヘッダー・本文の専用項目は結果に出しません。イベント名は出力されるため、CSVの共有前にも内容を確認してください。クリア操作でアプリが保持する入力と結果への参照を解除します。OSやブラウザの履歴・メモリの完全消去を保証するものではありません。公開Webページとして利用する場合のホスティング側のアクセスログは別です。機密性が高い場合は、事前にコードを確認したローカルHTMLをオフラインで利用してください。

## 対応形式と判定方法
- HTTPSの /g/collect、google-analytics.com / www.google-analytics.com / region数字.google-analytics.com / analytics.google.com のみを対象とします。
- 取得対象のURLにアクセスしたり、GA4へテストイベントを送信したりしません。
- v=2、G-形式のtid、英数字とアンダースコアのイベント名enを持つ、1要求1イベントのGETまたは単一のURLエンコード形式のPOST（text/plainを含む）を解析します。POST本文が欠落している場合やパラメータ重複・複数行のバッチ等は未解析です。ブラウザ向け収集パラメータは実装依存の観察上の形式であり、将来のGoogle公式仕様を保証するものではありません。
- 同一の測定ID・イベント名・クライアントID・セッションID・ページURLで時刻順に並べ、直前の要求との時間差が設定間隔以下の後続要求を反復候補として1件ずつ数えます。判定材料が不足している要求は別に数えます。正当な反復操作や再送も含まれます。
- HTTP 2xx、2xx以外、応答未確認を分離します。HTTP応答はGA4での処理・計上成功を保証しません。
- 独自の収集先、サーバーサイド送信、Measurement Protocol、対応外のバッチ、HARに収録されていない要求、実際の計上数、同意設定や集計除外の妥当性は対象外です。

## 架空サンプル
全9要求のうち、対象URL8、解析できた要求7、未解析1、対象外1。短時間反復候補2、判定材料不足1、HTTP 2xx 5、2xx以外1、応答未確認1、配信先2です。2秒の判定間隔を使用します。これは実在するサイトや顧客の計測結果ではありません。samples/sample.har は検証用に必要項目を持たせた架空JSONです。

## 公式資料（2026-12-11参照）
- [Chrome DevTools：HARエクスポート](https://developer.chrome.com/docs/devtools/network/reference)
- [Google Analytics：設定確認・トラブルシューティング](https://developers.google.com/analytics/devguides/collection/ga4/troubleshoot?hl=ja)
- [GA4：データ収集の確認](https://support.google.com/analytics/answer/9333790?hl=ja)

## 再検証
開発検証時のみPython、Playwright、Chrome/Chromiumが必要です。
    python3 tests/test_browser.py

制作：株式会社unravel。2026年12月11日にv1.0.0をMITライセンスで一般公開しました。配布ZIPと固定版の検証記録は公開準備時点の状態を保持しています。X上のカード実表示は投稿前に別途確認します。

## 制作・お問い合わせ

株式会社unravelが制作した無料ツールです。GA4・GTMの計測改善についてご相談がある場合は、[お問い合わせはこちら](https://unravelling-the-world.co.jp/media/contact/?utm_source=github&utm_medium=tool&utm_campaign=ga4_har_checker)。
