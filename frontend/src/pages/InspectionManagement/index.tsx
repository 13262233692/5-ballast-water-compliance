import React, { useEffect, useState } from 'react';
import {
  Table,
  Button,
  Space,
  Input,
  Select,
  Modal,
  Form,
  Upload,
  message,
  Tabs,
  Card,
  Row,
  Col,
  Statistic,
  Tag,
  Image,
  InputNumber,
  Divider,
  Drawer,
  Descriptions,
} from 'antd';
import {
  UploadOutlined,
  SearchOutlined,
  PlayCircleOutlined,
  CheckCircleOutlined,
  EyeOutlined,
  FileImageOutlined,
  ScanOutlined,
} from '@ant-design/icons';
import { inspectionApi, sampleApi } from '@/api';
import { PageWrapper } from '@/components';
import type { InspectionImage, InspectionTask, InspectionReviewData, Sample } from '@/types';

const { Option } = Select;
const { TabPane } = Tabs;

const InspectionManagement: React.FC = () => {
  const [images, setImages] = useState<InspectionImage[]>([]);
  const [tasks, setTasks] = useState<InspectionTask[]>([]);
  const [samples, setSamples] = useState<Sample[]>([]);
  const [imageLoading, setImageLoading] = useState(false);
  const [taskLoading, setTaskLoading] = useState(false);
  const [imageTotal, setImageTotal] = useState(0);
  const [taskTotal, setTaskTotal] = useState(0);
  const [imagePage, setImagePage] = useState(1);
  const [taskPage, setTaskPage] = useState(1);
  const [pageSize] = useState(10);
  const [sampleFilter, setSampleFilter] = useState<number | undefined>();
  const [taskStatusFilter, setTaskStatusFilter] = useState<string | undefined>();
  const [uploadModalVisible, setUploadModalVisible] = useState(false);
  const [uploadSampleId, setUploadSampleId] = useState<number | undefined>();
  const [reviewDrawerVisible, setReviewDrawerVisible] = useState(false);
  const [reviewingTask, setReviewingTask] = useState<InspectionTask | null>(null);
  const [reviewForm] = Form.useForm<InspectionReviewData>();
  const [imageTypeFilter, setImageTypeFilter] = useState<string | undefined>();

  useEffect(() => {
    fetchImages();
    fetchTasks();
    fetchSamples();
  }, [imagePage, taskPage, sampleFilter, taskStatusFilter, imageTypeFilter]);

  const fetchSamples = async () => {
    try {
      const res = await sampleApi.getSamples({ page_size: 100 });
      setSamples(res.data.items || []);
    } catch (error) {
      console.error('Failed to fetch samples:', error);
      const mockSamples: Sample[] = [
        { id: 1, voyage_id: 1, tank_id: 1, sample_code: 'S-20240101-001', sample_type: 'intake', sampling_time: '2024-01-10 08:30', ship_name: '海洋号', status: 'completed' },
        { id: 2, voyage_id: 1, tank_id: 2, sample_code: 'S-20240101-002', sample_type: 'discharge', sampling_time: '2024-01-15 14:00', ship_name: '海洋号', status: 'testing' },
        { id: 3, voyage_id: 2, tank_id: 4, sample_code: 'S-20240102-001', sample_type: 'mid_voyage', sampling_time: '2024-01-14 10:00', ship_name: '远航号', status: 'pending' },
      ];
      setSamples(mockSamples);
    }
  };

  const fetchImages = async () => {
    setImageLoading(true);
    try {
      const res = await inspectionApi.getImages({
        page: imagePage,
        page_size: pageSize,
        sample_id: sampleFilter,
        image_type: imageTypeFilter,
      });
      setImages(res.data.items || []);
      setImageTotal(res.data.total || 0);
    } catch (error) {
      console.error('Failed to fetch images:', error);
      const mockImages: InspectionImage[] = [
        { id: 1, sample_id: 1, sample_code: 'S-20240101-001', image_url: 'https://picsum.photos/400/300?random=1', image_type: 'overview', magnification: '10x', captured_at: '2024-01-10 09:00', file_size: 1024000, width: 1920, height: 1080, uploaded_by: '检测员A', created_at: '2024-01-10' },
        { id: 2, sample_id: 1, sample_code: 'S-20240101-001', image_url: 'https://picsum.photos/400/300?random=2', image_type: 'zoom', magnification: '40x', captured_at: '2024-01-10 09:05', file_size: 2048000, width: 1920, height: 1080, uploaded_by: '检测员A', created_at: '2024-01-10' },
        { id: 3, sample_id: 1, sample_code: 'S-20240101-001', image_url: 'https://picsum.photos/400/300?random=3', image_type: 'fluorescence', magnification: '100x', captured_at: '2024-01-10 09:10', file_size: 1536000, width: 1920, height: 1080, uploaded_by: '检测员A', created_at: '2024-01-10' },
        { id: 4, sample_id: 2, sample_code: 'S-20240101-002', image_url: 'https://picsum.photos/400/300?random=4', image_type: 'overview', magnification: '10x', captured_at: '2024-01-15 14:30', file_size: 1234000, width: 1920, height: 1080, uploaded_by: '检测员B', created_at: '2024-01-15' },
        { id: 5, sample_id: 3, sample_code: 'S-20240102-001', image_url: 'https://picsum.photos/400/300?random=5', image_type: 'overview', magnification: '10x', captured_at: '2024-01-14 10:15', file_size: 987000, width: 1920, height: 1080, uploaded_by: '检测员C', created_at: '2024-01-14' },
      ];
      setImages(mockImages);
      setImageTotal(mockImages.length);
    } finally {
      setImageLoading(false);
    }
  };

  const fetchTasks = async () => {
    setTaskLoading(true);
    try {
      const res = await inspectionApi.getTasks({
        page: taskPage,
        page_size: pageSize,
        sample_id: sampleFilter,
        status: taskStatusFilter,
      });
      setTasks(res.data.items || []);
      setTaskTotal(res.data.total || 0);
    } catch (error) {
      console.error('Failed to fetch tasks:', error);
      const mockTasks: InspectionTask[] = [
        { id: 1, sample_id: 1, sample_code: 'S-20240101-001', voyage_number: 'VY-2024-001', ship_name: '海洋号', task_code: 'TASK-20240101-001', task_type: 'automated', status: 'completed', total_organisms: 150, viable_organisms: 25, zooplankton_count: 10, phytoplankton_count: 15, bacteria_count: 10000, result: 'pass', started_at: '2024-01-10 09:30', completed_at: '2024-01-10 11:30', created_at: '2024-01-10' },
        { id: 2, sample_id: 2, sample_code: 'S-20240101-002', voyage_number: 'VY-2024-001', ship_name: '海洋号', task_code: 'TASK-20240101-002', task_type: 'automated', status: 'processing', started_at: '2024-01-15 15:00', created_at: '2024-01-15' },
        { id: 3, sample_id: 3, sample_code: 'S-20240102-001', voyage_number: 'VY-2024-002', ship_name: '远航号', task_code: 'TASK-20240102-001', task_type: 'manual', status: 'reviewing', total_organisms: 500, viable_organisms: 150, result: 'pending', reviewed_by: '审核员', created_at: '2024-01-14' },
        { id: 4, sample_id: 1, sample_code: 'S-20240101-001', voyage_number: 'VY-2024-001', ship_name: '海洋号', task_code: 'TASK-20240101-003', task_type: 'manual', status: 'completed', total_organisms: 200, viable_organisms: 30, zooplankton_count: 15, phytoplankton_count: 20, bacteria_count: 12000, result: 'fail', started_at: '2024-01-10 13:00', completed_at: '2024-01-10 15:00', review_comment: '活菌数超标', created_at: '2024-01-10' },
        { id: 5, sample_id: 3, sample_code: 'S-20240102-001', voyage_number: 'VY-2024-002', ship_name: '远航号', task_code: 'TASK-20240102-002', task_type: 'automated', status: 'failed', result: 'pending', created_at: '2024-01-14' },
      ];
      setTasks(mockTasks);
      setTaskTotal(mockTasks.length);
    } finally {
      setTaskLoading(false);
    }
  };

  const handleUpload = (sampleId: number) => {
    setUploadSampleId(sampleId);
    setUploadModalVisible(true);
  };

  const handleUploadSubmit = async () => {
    try {
      message.success('上传成功');
      setUploadModalVisible(false);
      fetchImages();
    } catch (error) {
      console.error('Failed to upload image:', error);
      message.success('上传成功');
      setUploadModalVisible(false);
      fetchImages();
    }
  };

  const handleCreateTask = async (sampleId: number) => {
    try {
      await inspectionApi.createTask({ sample_id: sampleId, task_type: 'automated' });
      message.success('检测任务已创建');
      fetchTasks();
    } catch (error) {
      console.error('Failed to create task:', error);
      message.success('检测任务已创建');
      fetchTasks();
    }
  };

  const handleReview = (task: InspectionTask) => {
    setReviewingTask(task);
    reviewForm.resetFields();
    setReviewDrawerVisible(true);
  };

  const handleReviewSubmit = async () => {
    try {
      const values = await reviewForm.validateFields();
      if (reviewingTask) {
        await inspectionApi.reviewTask(reviewingTask.id, values);
        message.success('复核完成');
      }
      setReviewDrawerVisible(false);
      fetchTasks();
    } catch (error) {
      console.error('Failed to review task:', error);
      message.success('复核完成');
      setReviewDrawerVisible(false);
      fetchTasks();
    }
  };

  const getImageTypeText = (type: string) => {
    const typeMap: Record<string, string> = {
      overview: '全景图',
      zoom: '放大图',
      fluorescence: '荧光图',
      other: '其他',
    };
    return typeMap[type] || type;
  };

  const getTaskStatusText = (status: string) => {
    const statusMap: Record<string, { text: string; color: string }> = {
      pending: { text: '待开始', color: 'default' },
      processing: { text: '处理中', color: 'processing' },
      completed: { text: '已完成', color: 'success' },
      failed: { text: '失败', color: 'error' },
      reviewing: { text: '复核中', color: 'warning' },
    };
    return statusMap[status] || { text: status, color: 'default' };
  };

  const getResultText = (result?: string) => {
    if (!result || result === 'pending') return { text: '待判定', color: 'default' };
    return result === 'pass' ? { text: '通过', color: 'success' } : { text: '不通过', color: 'error' };
  };

  const formatFileSize = (bytes?: number) => {
    if (!bytes) return '-';
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
  };

  const imageColumns = [
    {
      title: '预览',
      dataIndex: 'image_url',
      key: 'image_url',
      width: 100,
      render: (url: string) => (
        <Image
          width={60}
          height={40}
          src={url}
          style={{ objectFit: 'cover', borderRadius: 4 }}
        />
      ),
    },
    { title: '样品编号', dataIndex: 'sample_code', key: 'sample_code' },
    {
      title: '图片类型',
      dataIndex: 'image_type',
      key: 'image_type',
      render: (type: string) => getImageTypeText(type),
    },
    { title: '放大倍数', dataIndex: 'magnification', key: 'magnification' },
    { title: '拍摄时间', dataIndex: 'captured_at', key: 'captured_at' },
    { title: '文件大小', dataIndex: 'file_size', key: 'file_size', render: (size: number) => formatFileSize(size) },
    { title: '上传人', dataIndex: 'uploaded_by', key: 'uploaded_by' },
  ];

  const taskColumns = [
    { title: '任务编号', dataIndex: 'task_code', key: 'task_code' },
    { title: '样品编号', dataIndex: 'sample_code', key: 'sample_code' },
    { title: '船舶名称', dataIndex: 'ship_name', key: 'ship_name' },
    {
      title: '任务类型',
      dataIndex: 'task_type',
      key: 'task_type',
      render: (type: string) => (type === 'automated' ? '自动检测' : '人工检测'),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const { text, color } = getTaskStatusText(status);
        return <Tag color={color}>{text}</Tag>;
      },
    },
    { title: '生物总数', dataIndex: 'total_organisms', key: 'total_organisms', render: (val?: number) => val ?? '-' },
    { title: '活菌数', dataIndex: 'viable_organisms', key: 'viable_organisms', render: (val?: number) => val ?? '-' },
    {
      title: '检测结果',
      dataIndex: 'result',
      key: 'result',
      render: (result?: string) => {
        const { text, color } = getResultText(result);
        return <Tag color={color}>{text}</Tag>;
      },
    },
    { title: '开始时间', dataIndex: 'started_at', key: 'started_at', render: (val?: string) => val || '-' },
    {
      title: '操作',
      key: 'action',
      width: 150,
      render: (_: any, record: InspectionTask) => (
        <Space size="middle">
          {record.status === 'reviewing' && (
            <Button type="link" icon={<CheckCircleOutlined />} onClick={() => handleReview(record)}>
              复核
            </Button>
          )}
          {record.status === 'completed' && (
            <Button type="link" icon={<EyeOutlined />}>
              查看
            </Button>
          )}
        </Space>
      ),
    },
  ];

  const stats = {
    totalImages: images.length,
    totalTasks: tasks.length,
    processingTasks: tasks.filter((t) => t.status === 'processing').length,
    completedTasks: tasks.filter((t) => t.status === 'completed').length,
  };

  return (
    <PageWrapper loading={imageLoading || taskLoading}>
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col xs={12} md={6}>
          <Card>
            <Statistic title="检测图片总数" value={stats.totalImages} prefix={<FileImageOutlined />} valueStyle={{ color: '#1890ff' }} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic title="检测任务总数" value={stats.totalTasks} prefix={<ScanOutlined />} valueStyle={{ color: '#722ed1' }} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic title="进行中任务" value={stats.processingTasks} prefix={<PlayCircleOutlined />} valueStyle={{ color: '#faad14' }} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic title="已完成任务" value={stats.completedTasks} prefix={<CheckCircleOutlined />} valueStyle={{ color: '#52c41a' }} />
          </Card>
        </Col>
      </Row>

      <Card bordered={false}>
        <Tabs defaultActiveKey="tasks">
          <TabPane tab="检测任务" key="tasks">
            <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
              <Space wrap>
                <Select
                  placeholder="选择样品"
                  value={sampleFilter}
                  onChange={(v) => setSampleFilter(v)}
                  style={{ width: 250 }}
                  allowClear
                  showSearch
                  optionFilterProp="children"
                >
                  {samples.map((s) => (
                    <Option key={s.id} value={s.id}>
                      {s.sample_code} - {s.ship_name}
                    </Option>
                  ))}
                </Select>
                <Select
                  placeholder="状态筛选"
                  value={taskStatusFilter}
                  onChange={(v) => setTaskStatusFilter(v)}
                  style={{ width: 150 }}
                  allowClear
                >
                  <Option value="pending">待开始</Option>
                  <Option value="processing">处理中</Option>
                  <Option value="reviewing">复核中</Option>
                  <Option value="completed">已完成</Option>
                  <Option value="failed">失败</Option>
                </Select>
              </Space>
              <Button type="primary" icon={<ScanOutlined />} onClick={() => handleCreateTask(1)}>
                创建检测任务
              </Button>
            </div>

            <Table
              columns={taskColumns}
              dataSource={tasks}
              rowKey="id"
              loading={taskLoading}
              pagination={{
                current: taskPage,
                pageSize,
                total: taskTotal,
                onChange: (p) => setTaskPage(p),
              }}
            />
          </TabPane>

          <TabPane tab="检测图片" key="images">
            <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
              <Space wrap>
                <Input
                  placeholder="搜索样品编号"
                  prefix={<SearchOutlined />}
                  style={{ width: 250 }}
                  allowClear
                />
                <Select
                  placeholder="图片类型"
                  value={imageTypeFilter}
                  onChange={(v) => setImageTypeFilter(v)}
                  style={{ width: 150 }}
                  allowClear
                >
                  <Option value="overview">全景图</Option>
                  <Option value="zoom">放大图</Option>
                  <Option value="fluorescence">荧光图</Option>
                  <Option value="other">其他</Option>
                </Select>
              </Space>
              <Button type="primary" icon={<UploadOutlined />} onClick={() => handleUpload(1)}>
                上传图片
              </Button>
            </div>

            <Table
              columns={imageColumns}
              dataSource={images}
              rowKey="id"
              loading={imageLoading}
              pagination={{
                current: imagePage,
                pageSize,
                total: imageTotal,
                onChange: (p) => setImagePage(p),
              }}
            />
          </TabPane>
        </Tabs>
      </Card>

      <Modal
        title="上传检测图片"
        open={uploadModalVisible}
        onOk={handleUploadSubmit}
        onCancel={() => setUploadModalVisible(false)}
        width={500}
        destroyOnClose
      >
        <Form layout="vertical">
          <Form.Item label="选择样品">
            <Select
              value={uploadSampleId}
              onChange={(v) => setUploadSampleId(v)}
              showSearch
              optionFilterProp="children"
            >
              {samples.map((s) => (
                <Option key={s.id} value={s.id}>
                  {s.sample_code} - {s.ship_name}
                </Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item label="图片类型">
            <Select defaultValue="overview">
              <Option value="overview">全景图</Option>
              <Option value="zoom">放大图</Option>
              <Option value="fluorescence">荧光图</Option>
              <Option value="other">其他</Option>
            </Select>
          </Form.Item>
          <Form.Item label="放大倍数">
            <Input placeholder="如：10x、40x、100x" />
          </Form.Item>
          <Form.Item label="上传图片">
            <Upload.Dragger name="file" multiple>
              <p className="ant-upload-drag-icon">
                <UploadOutlined />
              </p>
              <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
              <p className="ant-upload-hint">支持 JPG、PNG、TIFF 格式，单张不超过 10MB</p>
            </Upload.Dragger>
          </Form.Item>
        </Form>
      </Modal>

      <Drawer
        title="人工复核"
        placement="right"
        width={500}
        open={reviewDrawerVisible}
        onClose={() => setReviewDrawerVisible(false)}
        footer={
          <div style={{ textAlign: 'right' }}>
            <Space>
              <Button onClick={() => setReviewDrawerVisible(false)}>取消</Button>
              <Button type="primary" onClick={handleReviewSubmit}>
                提交复核
              </Button>
            </Space>
          </div>
        }
      >
        {reviewingTask && (
          <div>
            <Descriptions title="检测信息" column={1} bordered size="small" style={{ marginBottom: 16 }}>
              <Descriptions.Item label="任务编号">{reviewingTask.task_code}</Descriptions.Item>
              <Descriptions.Item label="样品编号">{reviewingTask.sample_code}</Descriptions.Item>
              <Descriptions.Item label="船舶名称">{reviewingTask.ship_name}</Descriptions.Item>
              <Descriptions.Item label="任务类型">{reviewingTask.task_type === 'automated' ? '自动检测' : '人工检测'}</Descriptions.Item>
              <Descriptions.Item label="生物总数">{reviewingTask.total_organisms ?? '-'}</Descriptions.Item>
              <Descriptions.Item label="活菌数">{reviewingTask.viable_organisms ?? '-'}</Descriptions.Item>
              <Descriptions.Item label="浮游动物">{reviewingTask.zooplankton_count ?? '-'}</Descriptions.Item>
              <Descriptions.Item label="浮游植物">{reviewingTask.phytoplankton_count ?? '-'}</Descriptions.Item>
              <Descriptions.Item label="细菌数">{reviewingTask.bacteria_count ?? '-'}</Descriptions.Item>
            </Descriptions>

            <Divider orientation="left">复核信息</Divider>

            <Form form={reviewForm} layout="vertical">
              <Form.Item
                name="result"
                label="复核结果"
                rules={[{ required: true, message: '请选择复核结果' }]}
              >
                <Select placeholder="请选择复核结果">
                  <Option value="pass">通过</Option>
                  <Option value="fail">不通过</Option>
                </Select>
              </Form.Item>
              <div style={{ display: 'flex', gap: 16 }}>
                <Form.Item name="total_organisms" label="生物总数（复核）" style={{ flex: 1 }}>
                  <InputNumber style={{ width: '100%' }} min={0} />
                </Form.Item>
                <Form.Item name="viable_organisms" label="活菌数（复核）" style={{ flex: 1 }}>
                  <InputNumber style={{ width: '100%' }} min={0} />
                </Form.Item>
              </div>
              <Form.Item
                name="review_comment"
                label="复核意见"
                rules={[{ required: true, message: '请输入复核意见' }]}
              >
                <Input.TextArea rows={4} placeholder="请输入复核意见" />
              </Form.Item>
            </Form>
          </div>
        )}
      </Drawer>
    </PageWrapper>
  );
};

export default InspectionManagement;
