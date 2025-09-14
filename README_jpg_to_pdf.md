# JPG to PDF Converter

여러 JPG 파일을 하나의 PDF 파일로 변환하는 Flask 웹 애플리케이션입니다.

## 기능

- 여러 JPG/JPEG 파일 동시 업로드
- 순서대로 PDF로 변환
- 자동 다운로드
- 반응형 웹 디자인
- 파일 크기 제한 (최대 50MB)

## 설치 및 실행

1. **필요한 패키지 설치:**
   ```bash
   pip install -r requirements.txt
   ```

   또는 개별 설치:
   ```bash
   pip install Flask==2.3.3 Pillow==10.0.1
   ```

2. **애플리케이션 실행:**
   ```bash
   python app.py
   ```

3. **브라우저에서 접속:**
   - http://127.0.0.1:5000

## 사용방법

1. 웹페이지에서 "JPG 파일 선택하기" 버튼 클릭
2. 여러 JPG/JPEG 파일 선택 (Ctrl+클릭으로 다중 선택)
3. "PDF로 변환하기" 버튼 클릭
4. 변환 완료 후 자동으로 PDF 파일 다운로드

## 파일 구조

```
test/
├── app.py              # 메인 Flask 애플리케이션
├── requirements.txt    # 필요한 패키지 목록
├── uploads/           # 임시 업로드 폴더 (자동 생성)
└── README_jpg_to_pdf.md # 사용 설명서
```

## 주의사항

- JPG, JPEG 형식만 지원
- 최대 파일 크기: 50MB
- 임시 파일은 변환 후 자동 삭제
- 개발용 디버그 모드로 실행됨

## 종료

터미널에서 `Ctrl+C`로 서버를 종료할 수 있습니다.