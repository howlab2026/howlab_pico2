"""
web_server.py - 비동기 HTTP 웹 서버
라즈베리파이 피코2W MicroPython용

기능:
- asyncio 기반 비동기 HTTP 서버
- REST API 엔드포인트
- 정적 파일 서빙 (청크 전송)
- 센서 제어 및 데이터 수집 관리
"""

import asyncio
import json
import time
import gc


class WebServer:
    """비동기 HTTP 웹 서버"""

    def __init__(self, sensor_mgr, data_logger, host='0.0.0.0', port=80):
        self.sensor_mgr = sensor_mgr
        self.data_logger = data_logger
        self.host = host
        self.port = port
        self.sampling_interval = 1.0  # 초
        self.is_collecting = False
        self.latest_data = {}
        self._collect_task = None
        self._data_count = 0

    async def start(self):
        """서버 시작"""
        server = await asyncio.start_server(
            self._handle_client, self.host, self.port
        )
        print('웹 서버 시작: http://{}:{}'.format(self.host, self.port))
        await server.wait_closed()

    async def _handle_client(self, reader, writer):
        """클라이언트 요청 처리"""
        try:
            # 요청 라인 읽기
            request_line = await asyncio.wait_for(
                reader.readline(), timeout=5
            )
            if not request_line:
                return

            method, path, query = self._parse_request_line(
                request_line.decode('utf-8')
            )

            # 헤더 읽기
            content_length = 0
            while True:
                line = await asyncio.wait_for(reader.readline(), timeout=5)
                if line == b'\r\n' or line == b'\n' or not line:
                    break
                line_str = line.decode('utf-8').lower()
                if 'content-length' in line_str:
                    content_length = int(line_str.split(':')[1].strip())

            # 본문 읽기 (POST)
            body = None
            if content_length > 0:
                body = await asyncio.wait_for(
                    reader.read(content_length), timeout=5
                )

            # 라우팅
            await self._route(writer, method, path, query, body)

        except asyncio.TimeoutError:
            pass
        except Exception as e:
            print('요청 처리 오류: {}'.format(e))
            try:
                await self._send_error(writer, 500, str(e))
            except:
                pass
        finally:
            try:
                writer.close()
                await writer.wait_closed()
            except:
                pass
            gc.collect()

    def _urldecode(self, s):
        """URL 디코딩 (%xx 처리)"""
        if not s or '%' not in s:
            return s
        parts = s.split('%')
        res = parts[0]
        for p in parts[1:]:
            if len(p) >= 2:
                try:
                    res += chr(int(p[:2], 16)) + p[2:]
                except:
                    res += '%' + p
            else:
                res += '%' + p
        return res

    def _parse_request_line(self, line):
        """HTTP 요청 라인 파싱"""
        parts = line.strip().split(' ')
        method = parts[0] if parts else 'GET'
        full_path = parts[1] if len(parts) > 1 else '/'

        query = {}
        path = full_path
        if '?' in full_path:
            path, qs = full_path.split('?', 1)
            for pair in qs.split('&'):
                if '=' in pair:
                    k, v = pair.split('=', 1)
                    query[self._urldecode(k)] = self._urldecode(v)

        path = self._urldecode(path)
        return method, path, query

    async def _route(self, writer, method, path, query, body):
        """요청 라우팅"""
        # ── 정적 파일 ──
        if path == '/' or path == '/index.html':
            await self._serve_file(writer, 'www/index.html', 'text/html')
            return

        # ── API 엔드포인트 ──
        if path == '/api/sensors':
            await self._api_sensors(writer)

        elif path == '/api/sensors/config':
            await self._api_sensors_config(writer)

        elif path == '/api/sensor/configure' and method == 'POST':
            await self._api_sensor_configure(writer, body)

        elif path == '/api/sensor/custom/add' and method == 'POST':
            await self._api_sensor_custom_add(writer, body)

        elif path == '/api/sensor/custom/delete' and method == 'POST':
            await self._api_sensor_custom_delete(writer, body)

        elif path == '/api/sensor/test' and method == 'POST':
            await self._api_sensor_test(writer, body)

        elif path == '/api/sensor/select' and method == 'POST':
            await self._api_sensor_select(writer, body)

        elif path == '/api/start' and method == 'POST':
            await self._api_start(writer, body)

        elif path == '/api/stop' and method == 'POST':
            await self._api_stop(writer)

        elif path == '/api/data/live':
            await self._api_live_data(writer)

        elif path == '/api/interval' and method == 'POST':
            await self._api_set_interval(writer, body)

        elif path == '/api/files':
            await self._api_list_files(writer)

        elif path == '/api/file/delete' or path.startswith('/api/file/delete/'):
            filename = query.get('file') or query.get('filename')
            if not filename and path.startswith('/api/file/delete/'):
                filename = path[17:]
            if not filename and body:
                try:
                    b_str = body.decode('utf-8') if isinstance(body, bytes) else str(body)
                    filename = json.loads(b_str).get('filename')
                except:
                    pass
            await self._api_delete_file(writer, filename)

        elif path.startswith('/api/file/') and method == 'DELETE':
            filename = path[10:]
            await self._api_delete_file(writer, filename)

        elif path == '/api/files/delete_all':
            await self._api_delete_all_files(writer)

        elif path.startswith('/api/file/'):
            filename = path[10:]
            fmt = query.get('format', 'csv')
            await self._api_get_file(writer, filename, fmt)

        elif path == '/api/fs/list':
            req_dir = query.get('dir', '/')
            await self._api_fs_list(writer, req_dir)

        elif path == '/api/fs/read':
            file_path = query.get('path', '')
            await self._api_fs_read(writer, file_path)

        elif path == '/api/fs/save' and method == 'POST':
            await self._api_fs_save(writer, body)

        elif path == '/api/fs/delete' and method == 'POST':
            await self._api_fs_delete(writer, body)

        elif path == '/api/status':
            await self._api_status(writer)

        else:
            await self._send_error(writer, 404, 'Not Found')

    # ── API 핸들러들 ──

    async def _api_sensors(self, writer):
        """센서 목록 반환"""
        data = self.sensor_mgr.get_sensors_config()['sensors']
        await self._send_json(writer, data)

    async def _api_sensors_config(self, writer):
        """센서 및 Grove Shield 포트 설정 정보 반환"""
        data = self.sensor_mgr.get_sensors_config()
        await self._send_json(writer, data)

    async def _api_sensor_custom_add(self, writer, body):
        """커스텀 센서 등록"""
        try:
            data = json.loads(body)
            sid, cfg = self.sensor_mgr.add_custom_sensor(data)
            await self._send_json(writer, {'ok': True, 'id': sid, 'sensor': cfg})
        except Exception as e:
            await self._send_error(writer, 400, str(e))

    async def _api_sensor_custom_delete(self, writer, body):
        """커스텀 센서 삭제"""
        try:
            data = json.loads(body)
            sid = data.get('id') or data.get('sensor_id')
            ok = self.sensor_mgr.delete_custom_sensor(sid)
            await self._send_json(writer, {'ok': ok})
        except Exception as e:
            await self._send_error(writer, 400, str(e))

    async def _api_sensor_test(self, writer, body):
        """센서 등록 전 즉시 테스트 읽기"""
        try:
            data = json.loads(body)
            cat = data.get('category', 'analog')
            port = data.get('port', 'A0')
            options = data.get('options', {})
            res = self.sensor_mgr.test_read(cat, port, options)
            await self._send_json(writer, res)
        except Exception as e:
            await self._send_error(writer, 400, str(e))

    async def _api_sensor_configure(self, writer, body):
        """센서 Grove 포트/핀 변경"""
        try:
            params = json.loads(body)
            sid = params.get('sensor_id') or params.get('id')
            port = params.get('port')
            custom_pin = params.get('pin')
            ok, msg = self.sensor_mgr.configure_port(sid, port, custom_pin)
            await self._send_json(writer, {
                'ok': ok,
                'msg': msg,
                'sensor_id': sid,
                'port': port
            })
        except Exception as e:
            await self._send_error(writer, 400, str(e))

    async def _api_sensor_select(self, writer, body):
        """센서 선택/해제"""
        try:
            data = json.loads(body)
            sid = data.get('id', '')
            selected = data.get('selected', True)

            if selected:
                ok = self.sensor_mgr.select(sid)
            else:
                self.sensor_mgr.deselect(sid)
                ok = True

            await self._send_json(writer, {'ok': ok})
        except Exception as e:
            await self._send_error(writer, 400, str(e))

    async def _api_start(self, writer, body):
        """데이터 수집 시작"""
        if self.is_collecting:
            await self._send_json(writer, {
                'ok': False, 'msg': '이미 수집 중입니다'
            })
            return

        decimals = -1
        try:
            if body:
                b_str = body.decode('utf-8') if isinstance(body, bytes) else str(body)
                params = json.loads(b_str)
                interval = params.get('interval', self.sampling_interval)
                self.sampling_interval = max(0.1, min(60.0, float(interval)))
                if 'decimals' in params and params['decimals'] is not None:
                    decimals = int(params['decimals'])
        except Exception as e:
            print('수집 파라미터 파싱 오류:', e)

        selected = self.sensor_mgr.get_selected_ids()
        if not selected:
            await self._send_json(writer, {
                'ok': False, 'msg': '선택된 센서가 없습니다'
            })
            return

        filename = self.data_logger.start(selected, decimals=decimals)
        self.is_collecting = True
        self._data_count = 0
        self._collect_task = asyncio.create_task(self._collect_loop())

        await self._send_json(writer, {
            'ok': True,
            'file': filename,
            'interval': self.sampling_interval,
            'decimals': decimals
        })

    async def _api_stop(self, writer):
        """데이터 수집 정지"""
        fname = self._stop_collecting()
        await self._send_json(writer, {
            'ok': True,
            'file': fname,
            'count': self._data_count
        })

    async def _api_live_data(self, writer):
        """실시간 데이터 반환"""
        await self._send_json(writer, {
            'data': self.latest_data,
            'collecting': self.is_collecting,
            'interval': self.sampling_interval,
            'count': self._data_count
        })

    async def _api_set_interval(self, writer, body):
        """샘플링 간격 설정"""
        try:
            data = json.loads(body)
            self.sampling_interval = max(0.1, min(60.0, float(data.get('interval', 1))))
            await self._send_json(writer, {
                'ok': True,
                'interval': self.sampling_interval
            })
        except Exception as e:
            await self._send_error(writer, 400, str(e))

    async def _api_list_files(self, writer):
        """파일 목록 반환"""
        files = self.data_logger.list_files()
        await self._send_json(writer, files)

    async def _api_get_file(self, writer, filename, fmt):
        """파일 다운로드 (CSV 또는 JSON)"""
        if fmt == 'json':
            content = self.data_logger.file_to_json(filename)
            if content:
                await self._send_response(
                    writer, 200, 'application/json',
                    content.encode('utf-8'),
                    'Content-Disposition: attachment; filename="{}.json"\r\n'.format(
                        filename.replace('.csv', '')
                    )
                )
            else:
                await self._send_error(writer, 404, '파일을 찾을 수 없습니다')
        else:
            # CSV 파일 청크 전송 (로컬 PC 다운로드 전용 바이너리 스트리밍)
            clean_name = filename.split('/')[-1].split('\\')[-1]
            size = self.data_logger.get_file_size(clean_name)
            if size == 0:
                await self._send_error(writer, 404, '파일을 찾을 수 없습니다')
                return

            header = (
                'HTTP/1.0 200 OK\r\n'
                'Content-Type: application/octet-stream\r\n'
                'Content-Length: {}\r\n'
                'Content-Disposition: attachment; filename="{}"\r\n'
                'Access-Control-Allow-Origin: *\r\n'
                'Access-Control-Expose-Headers: Content-Disposition\r\n'
                'Connection: close\r\n\r\n'
            ).format(size, clean_name)
            writer.write(header.encode())
            await writer.drain()

            for chunk in self.data_logger.read_file_chunked(clean_name):
                if chunk is None:
                    break
                writer.write(chunk if isinstance(chunk, bytes) else chunk.encode())
                await writer.drain()

    async def _api_delete_file(self, writer, filename):
        """이력 CSV 파일 삭제 (안전성 및 디코딩 보강)"""
        if not filename:
            await self._send_json(writer, {'ok': False, 'msg': '파일명이 없습니다'})
            return
        if '%' in filename:
            filename = filename.replace('%20', ' ')
        ok = self.data_logger.delete_file(filename)
        if not ok:
            import os
            clean_name = filename.split('/')[-1].split('\\')[-1]
            for p in ['data/' + clean_name, clean_name, '/' + clean_name, '/data/' + clean_name]:
                try:
                    os.remove(p)
                    ok = True
                    break
                except OSError:
                    pass
        print('이력 파일 삭제 결과: {} -> {}'.format(filename, ok))
        await self._send_json(writer, {'ok': ok, 'filename': filename, 'msg': '삭제 완료' if ok else '삭제 실패'})

    async def _api_delete_all_files(self, writer):
        """모든 이력 CSV 파일 일괄 삭제"""
        count = self.data_logger.delete_all_files()
        print('모든 이력 파일 삭제 완료: {}건'.format(count))
        await self._send_json(writer, {'ok': True, 'count': count, 'msg': '{}개 파일 삭제 완료'.format(count)})

    async def _api_fs_list(self, writer, req_dir):
        """피코 파일/디렉토리 목록 탐색"""
        import os
        if not req_dir:
            req_dir = '/'
        if not req_dir.startswith('/'):
            req_dir = '/' + req_dir
        if req_dir != '/' and req_dir.endswith('/'):
            req_dir = req_dir[:-1]

        target = '.' if req_dir == '/' else req_dir[1:]
        items = []
        try:
            names = os.listdir(target)
            for name in sorted(names):
                full_path = '{}/{}'.format(req_dir if req_dir != '/' else '', name)
                is_dir = False
                size = 0
                check_path = name if target == '.' else '{}/{}'.format(target, name)
                try:
                    stat = os.stat(check_path)
                    is_dir = (stat[0] & 0o170000) == 0o040000
                    size = stat[6]
                except:
                    pass
                items.append({
                    'name': name,
                    'path': full_path,
                    'is_dir': is_dir,
                    'size': size,
                    'size_str': self.data_logger._format_size(size) if not is_dir else '폴더'
                })
            await self._send_json(writer, {'ok': True, 'dir': req_dir, 'items': items})
        except Exception as e:
            await self._send_error(writer, 400, str(e))

    async def _api_fs_read(self, writer, file_path):
        """텍스트 파일 내용 읽기"""
        if not file_path:
            await self._send_error(writer, 400, '경로가 비어 있습니다')
            return
        local_path = file_path[1:] if file_path.startswith('/') else file_path
        try:
            with open(local_path, 'r', encoding='utf-8') as f:
                content = f.read()
            await self._send_json(writer, {'ok': True, 'path': file_path, 'content': content})
        except Exception as e:
            await self._send_error(writer, 400, str(e))

    async def _api_fs_save(self, writer, body):
        """텍스트 파일 내용 저장 (웹 편집기 지원)"""
        try:
            data = json.loads(body)
            file_path = data.get('path', '')
            content = data.get('content', '')
            if not file_path:
                await self._send_error(writer, 400, '경로가 비어 있습니다')
                return
            local_path = file_path[1:] if file_path.startswith('/') else file_path
            with open(local_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print('웹 편집기 파일 저장 완료:', local_path)
            await self._send_json(writer, {'ok': True, 'path': file_path})
        except Exception as e:
            await self._send_error(writer, 400, str(e))

    async def _api_fs_delete(self, writer, body):
        """피코 파일/폴더 삭제"""
        import os
        try:
            data = json.loads(body)
            file_path = data.get('path', '')
            local_path = file_path[1:] if file_path.startswith('/') else file_path
            try:
                os.remove(local_path)
            except OSError:
                os.rmdir(local_path)
            await self._send_json(writer, {'ok': True, 'path': file_path})
        except Exception as e:
            await self._send_error(writer, 400, str(e))

    async def _api_status(self, writer):
        """시스템 상태 반환"""
        gc.collect()
        free_mem = gc.mem_free()
        await self._send_json(writer, {
            'collecting': self.is_collecting,
            'interval': self.sampling_interval,
            'selected_sensors': len(self.sensor_mgr.selected),
            'data_count': self._data_count,
            'current_file': self.data_logger.current_file,
            'free_memory': free_mem,
            'free_mem_str': '{:.1f} KB'.format(free_mem / 1024)
        })

    # ── 데이터 수집 루프 ──

    async def _collect_loop(self):
        """비동기 센서 데이터 수집 루프"""
        print('데이터 수집 시작 (간격: {}s)'.format(self.sampling_interval))
        try:
            while self.is_collecting:
                data = self.sensor_mgr.read_selected()
                self.latest_data = data
                self.data_logger.log(data)
                self._data_count += 1
                await asyncio.sleep(self.sampling_interval)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print('수집 루프 오류: {}'.format(e))
        finally:
            print('데이터 수집 루프 종료')

    def _stop_collecting(self):
        """수집 정지"""
        self.is_collecting = False
        if self._collect_task:
            self._collect_task.cancel()
            self._collect_task = None
        return self.data_logger.stop()

    # ── HTTP 응답 유틸리티 ──

    async def _serve_file(self, writer, filepath, content_type):
        """정적 파일 청크 서빙"""
        try:
            import os
            stat = os.stat(filepath)
            size = stat[6]

            header = (
                'HTTP/1.0 200 OK\r\n'
                'Content-Type: {}; charset=utf-8\r\n'
                'Content-Length: {}\r\n'
                'Cache-Control: no-cache\r\n'
                'Connection: close\r\n\r\n'
            ).format(content_type, size)
            writer.write(header.encode())
            await writer.drain()

            with open(filepath, 'rb') as f:
                while True:
                    chunk = f.read(512)
                    if not chunk:
                        break
                    writer.write(chunk)
                    await writer.drain()
        except OSError:
            await self._send_error(writer, 404, '파일을 찾을 수 없습니다')

    async def _send_json(self, writer, data):
        """JSON 응답 안전 청크 전송 (한글 UTF-8 바이트 길이 정확 계산)"""
        body_bytes = json.dumps(data).encode('utf-8')
        header = (
            'HTTP/1.0 200 OK\r\n'
            'Content-Type: application/json; charset=utf-8\r\n'
            'Content-Length: {}\r\n'
            'Access-Control-Allow-Origin: *\r\n'
            'Connection: close\r\n\r\n'
        ).format(len(body_bytes))
        writer.write(header.encode())
        await writer.drain()

        # 512바이트씩 청크 스트리밍 전송
        chunk_size = 512
        for i in range(0, len(body_bytes), chunk_size):
            writer.write(body_bytes[i:i + chunk_size])
            await writer.drain()

    async def _send_response(self, writer, status, content_type, body_bytes, extra=''):
        """일반 HTTP 응답 전송"""
        status_text = {200: 'OK', 400: 'Bad Request', 404: 'Not Found', 500: 'Error'}
        header = (
            'HTTP/1.0 {} {}\r\n'
            'Content-Type: {}\r\n'
            'Content-Length: {}\r\n'
            '{}'
            'Connection: close\r\n\r\n'
        ).format(status, status_text.get(status, 'OK'), content_type, len(body_bytes), extra)
        writer.write(header.encode())
        writer.write(body_bytes)
        await writer.drain()

    async def _send_error(self, writer, status, message):
        """에러 응답 전송"""
        body = json.dumps({'error': message})
        status_text = {400: 'Bad Request', 404: 'Not Found', 500: 'Error'}
        header = (
            'HTTP/1.0 {} {}\r\n'
            'Content-Type: application/json\r\n'
            'Content-Length: {}\r\n'
            'Connection: close\r\n\r\n'
        ).format(status, status_text.get(status, 'Error'), len(body))
        writer.write(header.encode())
        writer.write(body.encode())
        await writer.drain()
