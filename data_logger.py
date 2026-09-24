"""
data_logger.py - CSV 데이터 로깅 모듈
라즈베리파이 피코2W MicroPython용

기능:
- CSV 파일 자동 생성 (타임스탬프 기반 파일명)
- 데이터 행 추가
- 파일 목록 조회
- CSV → JSON 변환
- 파일 삭제
"""

import os
import time
import json
import gc


class DataLogger:
    """CSV 데이터 로깅 클래스"""

    def __init__(self, data_dir='data'):
        self.data_dir = data_dir
        self.current_file = None
        self.is_logging = False
        self.sensor_ids = []
        self.row_count = 0
        self.start_ticks = 0
        self.decimals = -1
        self._ensure_dir()

    def _ensure_dir(self):
        """데이터 디렉토리 생성"""
        try:
            os.mkdir(self.data_dir)
        except OSError:
            pass  # 이미 존재

    def _make_filename(self):
        """타임스탬프 기반 파일명 생성"""
        t = time.localtime()
        return '{:04d}{:02d}{:02d}_{:02d}{:02d}{:02d}.csv'.format(
            t[0], t[1], t[2], t[3], t[4], t[5]
        )

    def start(self, sensor_ids, decimals=None):
        """데이터 수집 시작 - CSV 헤더 작성 및 소수점 자릿수 설정"""
        if self.is_logging:
            self.stop()

        if decimals is not None:
            try:
                self.decimals = int(decimals)
            except:
                self.decimals = -1
        else:
            self.decimals = -1

        filename = self._make_filename()
        self.current_file = '{}/{}'.format(self.data_dir, filename)
        self.sensor_ids = list(sensor_ids)
        self.row_count = 0
        self.start_ticks = time.ticks_ms()

        # CSV 헤더 작성
        header = 'time_s'
        for sid in self.sensor_ids:
            header += ',' + sid
        header += '\n'

        with open(self.current_file, 'w') as f:
            f.write(header)

        self.is_logging = True
        print('로깅 시작: {} (소수점 자릿수: {})'.format(self.current_file, self.decimals))
        return filename

    def log(self, data):
        """데이터 한 행 기록 (소수점 자릿수 반영)"""
        if not self.is_logging or not self.current_file:
            return

        # 시작 시점 기준 경과 시간 (초)
        elapsed = time.ticks_diff(time.ticks_ms(), self.start_ticks) / 1000.0

        row = '{:.2f}'.format(elapsed)
        for sid in self.sensor_ids:
            val = data.get(sid)
            if val is not None:
                if sid == 'hall':
                    try:
                        row += ',{}'.format(int(val))
                    except:
                        row += ',{}'.format(val)
                elif self.decimals is not None and self.decimals >= 0:
                    try:
                        fval = float(val)
                        fmt = '{:.' + str(self.decimals) + 'f}'
                        row += ',' + fmt.format(fval)
                    except (ValueError, TypeError):
                        row += ',{}'.format(val)
                else:
                    try:
                        fval = float(val)
                        row += ',{:.2f}'.format(fval)
                    except (ValueError, TypeError):
                        row += ',{}'.format(val)
            else:
                row += ','
        row += '\n'

        try:
            with open(self.current_file, 'a') as f:
                f.write(row)
            self.row_count += 1
        except OSError as e:
            print('로깅 오류: {}'.format(e))

    def stop(self):
        """데이터 수집 정지"""
        self.is_logging = False
        self.decimals = -1
        fname = self.current_file
        rows = self.row_count
        self.current_file = None
        self.sensor_ids = []
        self.row_count = 0
        print('로깅 정지: {} ({} rows)'.format(fname, rows))
        gc.collect()
        return fname

    def list_files(self):
        """저장된 CSV 파일 목록 반환"""
        try:
            files = os.listdir(self.data_dir)
            result = []
            for f in sorted(files, reverse=True):
                if f.endswith('.csv'):
                    path = '{}/{}'.format(self.data_dir, f)
                    try:
                        stat = os.stat(path)
                        size = stat[6]
                        result.append({
                            'name': f,
                            'size': size,
                            'size_str': self._format_size(size)
                        })
                    except:
                        pass
            return result
        except OSError:
            return []

    def _format_size(self, size):
        """파일 크기 포맷팅"""
        if size < 1024:
            return '{} B'.format(size)
        elif size < 1024 * 1024:
            return '{:.1f} KB'.format(size / 1024)
        else:
            return '{:.1f} MB'.format(size / (1024 * 1024))

    def read_file(self, filename):
        """CSV 파일 내용 읽기"""
        path = '{}/{}'.format(self.data_dir, filename)
        try:
            with open(path, 'r') as f:
                return f.read()
        except OSError:
            return None

    def read_file_chunked(self, filename, chunk_size=512):
        """CSV 파일 청크 단위 읽기 (바이너리 모드로 안전 전송)"""
        clean_name = filename.split('/')[-1].split('\\')[-1]
        candidates = [
            '{}/{}'.format(self.data_dir, clean_name),
            clean_name,
            '/' + clean_name,
            '/{}/{}'.format(self.data_dir, clean_name)
        ]
        target_path = None
        for p in candidates:
            try:
                os.stat(p)
                target_path = p
                break
            except OSError:
                pass

        if not target_path:
            return

        try:
            with open(target_path, 'rb') as f:
                while True:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    yield chunk
        except OSError:
            pass

    def file_to_json(self, filename):
        """CSV → JSON 변환"""
        path = '{}/{}'.format(self.data_dir, filename)
        try:
            with open(path, 'r') as f:
                lines = f.readlines()
        except OSError:
            return None

        if len(lines) < 1:
            return None

        headers = lines[0].strip().split(',')
        data = []

        for line in lines[1:]:
            values = line.strip().split(',')
            row = {}
            for i, h in enumerate(headers):
                if i < len(values):
                    try:
                        row[h] = float(values[i]) if values[i] else None
                    except ValueError:
                        row[h] = values[i]
            data.append(row)

        result = {
            'filename': filename,
            'headers': headers,
            'count': len(data),
            'data': data
        }

        gc.collect()
        return json.dumps(result)

    def delete_file(self, filename):
        """CSV 파일 삭제 (경로 및 예외 처리 강화)"""
        if not filename:
            return False
        clean_name = filename.split('/')[-1].split('\\')[-1]
        if not clean_name.endswith('.csv'):
            return False

        candidates = [
            '{}/{}'.format(self.data_dir, clean_name),
            clean_name,
            '/' + clean_name,
            '/{}/{}'.format(self.data_dir, clean_name)
        ]
        for p in candidates:
            try:
                os.remove(p)
                print('파일 삭제 성공: {}'.format(p))
                return True
            except OSError:
                pass
        return False

    def delete_all_files(self):
        """모든 CSV 이력 파일 삭제"""
        count = 0
        try:
            files = os.listdir(self.data_dir)
            for f in files:
                if f.endswith('.csv'):
                    try:
                        os.remove('{}/{}'.format(self.data_dir, f))
                        count += 1
                    except OSError:
                        pass
        except OSError:
            pass
        return count

    def get_file_size(self, filename):
        """파일 크기 반환"""
        clean_name = filename.split('/')[-1].split('\\')[-1]
        candidates = [
            '{}/{}'.format(self.data_dir, clean_name),
            clean_name,
            '/' + clean_name,
            '/{}/{}'.format(self.data_dir, clean_name)
        ]
        for p in candidates:
            try:
                return os.stat(p)[6]
            except OSError:
                pass
        return 0

    def get_status(self):
        """현재 로깅 상태 반환"""
        return {
            'logging': self.is_logging,
            'file': self.current_file,
            'rows': self.row_count,
            'sensors': self.sensor_ids
        }
