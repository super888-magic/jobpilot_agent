import {
  CheckCircleOutlined,
  CloudUploadOutlined,
  DatabaseOutlined,
  FilePdfOutlined,
  FilterOutlined,
  HomeOutlined,
  LoginOutlined,
  OrderedListOutlined,
  PlayCircleOutlined,
  RobotOutlined,
  ThunderboltOutlined,
  UploadOutlined,
} from '@ant-design/icons';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Button,
  Card,
  Col,
  Descriptions,
  Empty,
  Form,
  Input,
  Layout,
  Menu,
  Progress,
  Row,
  Select,
  Space,
  Statistic,
  Table,
  Tabs,
  Tag,
  Timeline,
  Tooltip,
  Upload,
  message,
} from 'antd';
import type { ColumnsType } from 'antd/es/table';
import { useMemo, useState } from 'react';
import { Link, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import api, { Dashboard as DashboardType, Job, Recommendation, SampleResume, Task } from './api';

const { Header, Content, Sider } = Layout;

function useAuthed() {
  return Boolean(localStorage.getItem('jobpilot_token'));
}

function priorityColor(value: string) {
  return value === '高' ? 'red' : value === '中' ? 'gold' : 'default';
}

function AuthPage({ onAuthed }: { onAuthed: () => void }) {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const navigate = useNavigate();
  const mutation = useMutation({
    mutationFn: async (values: { email: string; password: string }) => {
      const path = mode === 'login' ? '/auth/login' : '/auth/register';
      const { data } = await api.post(path, values);
      return data as { access_token: string };
    },
    onSuccess: (data) => {
      localStorage.setItem('jobpilot_token', data.access_token);
      onAuthed();
      message.success(mode === 'login' ? '登录成功' : '注册成功');
      navigate('/');
    },
    onError: () => message.error('登录或注册失败，请检查邮箱和密码'),
  });

  return (
    <div className="auth-page">
      <div className="auth-hero">
        <h1>JobPilot Agent</h1>
        <p>把简历、岗位和投递计划连接成一个可执行的 AI 求职工作台。</p>
      </div>
      <Card title={mode === 'login' ? '登录工作台' : '创建演示账号'} className="auth-card">
        <Form layout="vertical" onFinish={(values) => mutation.mutate(values)}>
          <Form.Item name="email" label="邮箱" rules={[{ required: true, type: 'email' }]}>
            <Input placeholder="demo@example.com" autoComplete="email" />
          </Form.Item>
          <Form.Item name="password" label="密码" rules={[{ required: true, min: 6 }]}>
            <Input.Password placeholder="至少 6 位" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />
          </Form.Item>
          <Space>
            <Button type="primary" htmlType="submit" icon={<LoginOutlined />} loading={mutation.isPending}>
              {mode === 'login' ? '登录' : '注册'}
            </Button>
            <Button type="link" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>
              {mode === 'login' ? '创建账号' : '已有账号'}
            </Button>
          </Space>
        </Form>
      </Card>
    </div>
  );
}

function AppShell({ onLogout }: { onLogout: () => void }) {
  const location = useLocation();
  const navigate = useNavigate();
  const selected = location.pathname.split('/')[1] || 'dashboard';
  return (
    <Layout className="app-layout">
      <Sider width={232} className="side">
        <div className="brand">
          <RobotOutlined />
          <span>JobPilot</span>
        </div>
        <Menu
          theme="dark"
          selectedKeys={[selected]}
          items={[
            { key: 'dashboard', icon: <HomeOutlined />, label: <Link to="/">工作台</Link> },
            { key: 'samples', icon: <DatabaseOutlined />, label: <Link to="/samples">样例库</Link> },
            { key: 'resume', icon: <FilePdfOutlined />, label: <Link to="/resume">简历画像</Link> },
            { key: 'jobs', icon: <UploadOutlined />, label: <Link to="/jobs">岗位池</Link> },
            { key: 'agent', icon: <ThunderboltOutlined />, label: <Link to="/agent">Agent 分析</Link> },
            { key: 'tasks', icon: <OrderedListOutlined />, label: <Link to="/tasks">投递任务</Link> },
          ]}
        />
      </Sider>
      <Layout>
        <Header className="topbar">
          <div>
            <strong>AI 求职投递规划系统</strong>
            <span className="muted"> 真实产品增强版</span>
          </div>
          <Button
            onClick={() => {
              localStorage.removeItem('jobpilot_token');
              onLogout();
              navigate('/auth');
            }}
          >
            退出
          </Button>
        </Header>
        <Content className="content">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/samples" element={<SamplesPage />} />
            <Route path="/resume" element={<ResumePage />} />
            <Route path="/jobs" element={<JobsPage />} />
            <Route path="/agent" element={<AgentPage />} />
            <Route path="/tasks" element={<TasksPage />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
}

function Dashboard() {
  const { data, isLoading } = useQuery({
    queryKey: ['dashboard'],
    queryFn: async () => (await api.get('/dashboard')).data as DashboardType,
  });
  const taskPercent = data?.task_count ? Math.round((data.done_task_count / data.task_count) * 100) : 0;
  return (
    <Space direction="vertical" size="large" className="full">
      <Row gutter={[16, 16]}>
        <Col xs={24} md={6}><Card loading={isLoading}><Statistic title="岗位池" value={data?.job_count ?? 0} suffix="条" /></Card></Col>
        <Col xs={24} md={6}><Card loading={isLoading}><Statistic title="高优先级" value={data?.high_priority_count ?? 0} suffix="个" /></Card></Col>
        <Col xs={24} md={6}><Card loading={isLoading}><Statistic title="待办任务" value={data?.todo_task_count ?? 0} suffix="项" /></Card></Col>
        <Col xs={24} md={6}><Card loading={isLoading}><Statistic title="分析次数" value={data?.run_count ?? 0} suffix="次" /></Card></Col>
      </Row>
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={14}>
          <Card title="当前推荐 Top 5" extra={<Link to="/agent">查看分析</Link>}>
            {data?.top_recommendations?.length ? (
              <Timeline
                items={data.top_recommendations.map((item) => ({
                  color: item.priority === '高' ? 'red' : 'blue',
                  children: (
                    <Space>
                      <Tag color={priorityColor(item.priority)}>{item.priority}</Tag>
                      <strong>{item.company}</strong>
                      <span>{item.title}</span>
                      <Progress percent={item.score} size="small" className="inline-progress" />
                    </Space>
                  ),
                }))}
              />
            ) : (
              <Empty description="导入样例数据或上传岗位后运行 Agent" />
            )}
          </Card>
        </Col>
        <Col xs={24} lg={10}>
          <Card title="投递进度" extra={<Link to="/tasks">处理任务</Link>}>
            <Progress type="dashboard" percent={taskPercent} />
            <Descriptions column={1} size="small">
              <Descriptions.Item label="总任务">{data?.task_count ?? 0}</Descriptions.Item>
              <Descriptions.Item label="已完成">{data?.done_task_count ?? 0}</Descriptions.Item>
              <Descriptions.Item label="待处理">{data?.todo_task_count ?? 0}</Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>
      </Row>
      <Alert
        type="info"
        showIcon
        message="最快演示路径"
        description="进入样例库一键导入 1 份简历和 100 条岗位，再到 Agent 分析页生成推荐排序和投递任务。"
      />
    </Space>
  );
}

function SamplesPage() {
  const [resumeId, setResumeId] = useState(1);
  const queryClient = useQueryClient();
  const { data } = useQuery({
    queryKey: ['samples'],
    queryFn: async () => (await api.get('/samples/catalog')).data as { resumes: SampleResume[]; job_count: number; job_file: string },
  });
  const mutation = useMutation({
    mutationFn: async () => (await api.post('/samples/load-demo', { resume_id: resumeId, replace_existing: true })).data,
    onSuccess: (result) => {
      message.success(`已导入样例简历和 ${result.imported_jobs} 条岗位`);
      queryClient.invalidateQueries();
    },
    onError: () => message.error('样例导入失败'),
  });
  const selected = data?.resumes.find((item) => item.id === resumeId);
  return (
    <Space direction="vertical" size="large" className="full">
      <Card title="一键演示数据" extra={<Tag color="blue">{data?.job_count ?? 0} 条岗位样例</Tag>}>
        <Row gutter={[16, 16]}>
          <Col xs={24} md={10}>
            <Select
              className="full"
              value={resumeId}
              onChange={setResumeId}
              options={(data?.resumes ?? []).map((item) => ({ value: item.id, label: `${item.name} - ${item.target_role}` }))}
            />
          </Col>
          <Col xs={24} md={14}>
            <Button type="primary" icon={<CloudUploadOutlined />} loading={mutation.isPending} onClick={() => mutation.mutate()}>
              导入所选简历和 100 条岗位
            </Button>
          </Col>
        </Row>
      </Card>
      {selected ? (
        <Card title="样例画像预览">
          <Descriptions bordered column={1} size="small">
            <Descriptions.Item label="姓名">{selected.name}</Descriptions.Item>
            <Descriptions.Item label="目标岗位">{selected.target_role}</Descriptions.Item>
            <Descriptions.Item label="目标城市">{selected.city}</Descriptions.Item>
            <Descriptions.Item label="技能">{selected.skills.map((skill) => <Tag key={skill}>{skill}</Tag>)}</Descriptions.Item>
            <Descriptions.Item label="项目">{selected.project}</Descriptions.Item>
            <Descriptions.Item label="PDF">{selected.pdf}</Descriptions.Item>
          </Descriptions>
        </Card>
      ) : null}
      <Card title="样例覆盖范围">
        <Row gutter={[12, 12]}>
          {['AI应用工程师', '大模型应用开发', 'Agent工程师', '后端开发', '数据分析', 'AI平台', '前端开发', '算法工程师'].map((item) => (
            <Col key={item}><Tag color="processing">{item}</Tag></Col>
          ))}
        </Row>
      </Card>
    </Space>
  );
}

function ResumePage() {
  const queryClient = useQueryClient();
  const { data, isError, isFetching } = useQuery({
    queryKey: ['resume'],
    queryFn: async () => (await api.get('/resumes/current')).data,
    retry: false,
  });
  return (
    <Space direction="vertical" size="large" className="full">
      <Card title="简历上传与画像抽取" loading={isFetching && !data}>
        <Upload
          accept=".pdf"
          maxCount={1}
          customRequest={async ({ file, onSuccess, onError }) => {
            const form = new FormData();
            form.append('file', file as File);
            try {
              await api.post('/resumes/upload', form);
              message.success('简历解析完成');
              queryClient.invalidateQueries({ queryKey: ['resume'] });
              queryClient.invalidateQueries({ queryKey: ['dashboard'] });
              onSuccess?.({});
            } catch (error) {
              message.error('简历解析失败，请确认是文本型 PDF');
              onError?.(error as Error);
            }
          }}
        >
          <Button icon={<UploadOutlined />}>上传 PDF 简历</Button>
        </Upload>
      </Card>
      {isError ? <Alert type="warning" message="尚未上传简历" description="可以上传自己的 PDF，也可以在样例库一键导入演示简历。" /> : null}
      {data ? (
        <Card title="结构化画像">
          <Descriptions column={1} bordered size="small">
            <Descriptions.Item label="技能">{data.profile.skills.map((item: string) => <Tag key={item}>{item}</Tag>)}</Descriptions.Item>
            <Descriptions.Item label="关键词">{data.profile.target_keywords.map((item: string) => <Tag color="blue" key={item}>{item}</Tag>)}</Descriptions.Item>
            <Descriptions.Item label="项目">{data.profile.projects?.map((item: string) => <p key={item}>{item}</p>)}</Descriptions.Item>
          </Descriptions>
          <pre className="preview">{data.raw_text_preview}</pre>
        </Card>
      ) : null}
    </Space>
  );
}

function JobsPage() {
  const [keyword, setKeyword] = useState('');
  const queryClient = useQueryClient();
  const { data, isFetching } = useQuery({
    queryKey: ['jobs'],
    queryFn: async () => (await api.get('/jobs')).data as Job[],
  });
  const filtered = useMemo(() => {
    const text = keyword.trim().toLowerCase();
    if (!text) return data ?? [];
    return (data ?? []).filter((job) => [job.company, job.title, job.city, job.salary, job.tech_stack, job.jd].join(' ').toLowerCase().includes(text));
  }, [data, keyword]);
  const columns: ColumnsType<Job> = [
    { title: '公司', dataIndex: 'company', width: 160 },
    { title: '岗位', dataIndex: 'title', width: 180 },
    { title: '城市', dataIndex: 'city', width: 90 },
    { title: '薪资', dataIndex: 'salary', width: 110 },
    { title: '技术栈', dataIndex: 'tech_stack', render: (value) => String(value ?? '').split(/\s+/).slice(0, 5).map((item) => <Tag key={item}>{item}</Tag>) },
    { title: '来源', dataIndex: 'source', width: 100 },
  ];
  return (
    <Space direction="vertical" size="large" className="full">
      <Card title="岗位池" extra={<Tag>{filtered.length}/{data?.length ?? 0} 条</Tag>}>
        <Space wrap>
          <Input prefix={<FilterOutlined />} placeholder="搜索公司、岗位、城市、技术栈" value={keyword} onChange={(event) => setKeyword(event.target.value)} className="search-input" />
          <Upload
            accept=".csv"
            maxCount={1}
            showUploadList={false}
            customRequest={async ({ file, onSuccess, onError }) => {
              const form = new FormData();
              form.append('file', file as File);
              try {
                const result = await api.post('/jobs/import-csv', form);
                message.success(`导入 ${result.data.imported} 条，重复 ${result.data.skipped_duplicates} 条`);
                queryClient.invalidateQueries({ queryKey: ['jobs'] });
                queryClient.invalidateQueries({ queryKey: ['dashboard'] });
                onSuccess?.({});
              } catch (error) {
                message.error('CSV 导入失败');
                onError?.(error as Error);
              }
            }}
          >
            <Button icon={<UploadOutlined />}>上传 CSV</Button>
          </Upload>
          <Link to="/samples"><Button icon={<DatabaseOutlined />}>使用样例库</Button></Link>
        </Space>
      </Card>
      <Table rowKey="id" loading={isFetching} columns={columns} dataSource={filtered} pagination={{ pageSize: 12 }} expandable={{ expandedRowRender: (row) => <p>{row.jd}</p> }} />
    </Space>
  );
}

function AgentPage() {
  const queryClient = useQueryClient();
  const { data, isFetching } = useQuery({
    queryKey: ['recommendations'],
    queryFn: async () => (await api.get('/recommendations')).data as Recommendation[],
  });
  const mutation = useMutation({
    mutationFn: async (values: { city?: string; target_role?: string; salary_expectation?: string; tech_stack?: string }) => {
      const payload = { ...values, tech_stack: values.tech_stack?.split(/[,\s，]+/).filter(Boolean) ?? [] };
      return (await api.post('/agent/analyze', payload)).data;
    },
    onSuccess: () => {
      message.success('Agent 分析完成，推荐和任务已更新');
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    },
    onError: () => message.error('Agent 分析失败，请确认已上传简历并导入岗位'),
  });
  const evalMutation = useMutation({
    mutationFn: async () => (await api.post('/eval/run-samples')).data,
    onSuccess: (result) => message.info(result.message),
  });
  const columns: ColumnsType<Recommendation> = [
    { title: '优先级', dataIndex: 'priority', width: 90, render: (value) => <Tag color={priorityColor(value)}>{value}</Tag> },
    { title: '公司', render: (_, row) => row.job.company, width: 160 },
    { title: '岗位', render: (_, row) => row.job.title, width: 180 },
    { title: '匹配分', dataIndex: 'match_score', width: 180, render: (value) => <Progress percent={value} size="small" /> },
    { title: '推荐理由', dataIndex: 'reason' },
  ];
  return (
    <Space direction="vertical" size="large" className="full">
      <Card title="Agent 分析参数">
        <Form layout="inline" onFinish={(values) => mutation.mutate(values)} initialValues={{ city: '上海', target_role: 'AI应用工程师', salary_expectation: '18k-28k', tech_stack: 'Python FastAPI RAG Agent' }}>
          <Form.Item name="city"><Input placeholder="目标城市" /></Form.Item>
          <Form.Item name="target_role"><Input placeholder="目标岗位" /></Form.Item>
          <Form.Item name="salary_expectation"><Input placeholder="期望薪资" /></Form.Item>
          <Form.Item name="tech_stack"><Input placeholder="技术栈" className="wide-input" /></Form.Item>
          <Button type="primary" htmlType="submit" icon={<PlayCircleOutlined />} loading={mutation.isPending}>开始分析</Button>
          <Button icon={<CheckCircleOutlined />} loading={evalMutation.isPending} onClick={() => evalMutation.mutate()}>样例评测</Button>
        </Form>
      </Card>
      <Table
        rowKey="id"
        loading={isFetching || mutation.isPending}
        columns={columns}
        dataSource={data ?? []}
        pagination={{ pageSize: 10 }}
        expandable={{
          expandedRowRender: (row) => (
            <Tabs
              items={[
                { key: 'risks', label: '风险', children: row.risks.map((item) => <Tag key={item}>{item}</Tag>) },
                { key: 'suggestions', label: '建议', children: row.suggestions.map((item) => <Tag color="blue" key={item}>{item}</Tag>) },
                {
                  key: 'dimensions',
                  label: '评分维度',
                  children: Object.entries(row.dimensions).map(([key, value]) => <Progress key={key} percent={value} size="small" format={() => key} />),
                },
              ]}
            />
          ),
        }}
      />
    </Space>
  );
}

function TasksPage() {
  const queryClient = useQueryClient();
  const { data, isFetching } = useQuery({
    queryKey: ['tasks'],
    queryFn: async () => (await api.get('/applications/tasks')).data as Task[],
  });
  const mutation = useMutation({
    mutationFn: async ({ id, status }: { id: number; status: string }) => (await api.patch(`/applications/tasks/${id}`, { status })).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    },
  });
  const grouped = useMemo(() => {
    return (data ?? []).reduce<Record<string, Task[]>>((acc, task) => {
      acc[task.due_date] = [...(acc[task.due_date] ?? []), task];
      return acc;
    }, {});
  }, [data]);
  return (
    <Space direction="vertical" size="large" className="full">
      {Object.entries(grouped).map(([day, tasks]) => (
        <Card key={day} title={day} loading={isFetching}>
          <Space direction="vertical" className="full">
            {tasks.map((task) => (
              <Card size="small" key={task.id} className={task.status === 'done' ? 'task-done' : ''}>
                <Row gutter={[12, 12]} align="middle">
                  <Col xs={24} lg={15}>
                    <Space direction="vertical" size={4}>
                      <strong>{task.title}</strong>
                      <span className="muted">{task.reason}</span>
                      <Tag>{task.job.company}</Tag>
                    </Space>
                  </Col>
                  <Col xs={24} lg={9} className="task-actions">
                    <Tag color={task.status === 'done' ? 'green' : task.status === 'doing' ? 'blue' : 'default'}>{task.status}</Tag>
                    <Tooltip title="标记进行中"><Button size="small" onClick={() => mutation.mutate({ id: task.id, status: 'doing' })}>进行中</Button></Tooltip>
                    <Tooltip title="标记完成"><Button size="small" type="primary" onClick={() => mutation.mutate({ id: task.id, status: 'done' })}>完成</Button></Tooltip>
                  </Col>
                </Row>
              </Card>
            ))}
          </Space>
        </Card>
      ))}
      {!data?.length ? <Alert type="warning" message="还没有任务" description="请先导入岗位并运行 Agent 分析。" /> : null}
    </Space>
  );
}

export default function App() {
  const [authed, setAuthed] = useState(useAuthed());
  return (
    <Routes>
      <Route path="/auth" element={authed ? <Navigate to="/" /> : <AuthPage onAuthed={() => setAuthed(true)} />} />
      <Route path="/*" element={authed ? <AppShell onLogout={() => setAuthed(false)} /> : <Navigate to="/auth" />} />
    </Routes>
  );
}
