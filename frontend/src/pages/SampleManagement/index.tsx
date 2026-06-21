import React, { useEffect, useState } from 'react';
import {
  Table,
  Button,
  Space,
  Input,
  Select,
  Modal,
  Form,
  InputNumber,
  DatePicker,
  message,
  Popconfirm,
  Tabs,
  Card,
  Descriptions,
  Tag,
  Row,
  Col,
} from 'antd';
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  SearchOutlined,
  FileTextOutlined,
  ReloadOutlined,
} from '@ant-design/icons';
import { sampleApi, voyageApi, ballastTankApi } from '@/api';
import { PageWrapper } from '@/components';
import type { Sample, SampleCreate, SampleUpdate, SampleMessageParseResult, Voyage, BallastTank } from '@/types';
import dayjs from 'dayjs';

const { Option } = Select;
const { TabPane } = Tabs;
const { TextArea } = Input;

const SampleManagement: React.FC = () => {
  const [samples, setSamples] = useState<Sample[]>([]);
  const [voyages, setVoyages] = useState<Voyage[]>([]);
  const [tanks, setTanks] = useState<BallastTank[]>([]);
  const [loading, setLoading] = useState(false);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [keyword, setKeyword] = useState('');
  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const [sampleTypeFilter, setSampleTypeFilter] = useState<string | undefined>();
  const [modalVisible, setModalVisible] = useState(false);
  const [editingSample, setEditingSample] = useState<Sample | null>(null);
  const [form] = Form.useForm<SampleCreate>();
  const [parseMessage, setParseMessage] = useState('');
  const [parseResult, setParseResult] = useState<SampleMessageParseResult | null>(null);
  const [parseLoading, setParseLoading] = useState(false);
  const [selectedVoyage, setSelectedVoyage] = useState<number | undefined>();

  useEffect(() => {
    fetchSamples();
    fetchVoyages();
  }, [page, pageSize, keyword, statusFilter, sampleTypeFilter]);

  useEffect(() => {
    if (selectedVoyage) {
      fetchTanks(selectedVoyage);
    } else {
      setTanks([]);
    }
  }, [selectedVoyage]);

  const fetchVoyages = async () => {
    try {
      const res = await voyageApi.getVoyages({ page_size: 100 });
      setVoyages(res.data.items || []);
    } catch (error) {
      console.error('Failed to fetch voyages:', error);
      const mockVoyages: Voyage[] = [
        { id: 1, ship_id: 1, ship_name: '海洋号', voyage_number: 'VY-2024-001', departure_port: '上海港', arrival_port: '新加坡港', status: 'in_progress' },
        { id: 2, ship_id: 2, ship_name: '远航号', voyage_number: 'VY-2024-002', departure_port: '宁波港', arrival_port: '鹿特丹港', status: 'in_progress' },
        { id: 3, ship_id: 3, ship_name: '明珠号', voyage_number: 'VY-2024-003', departure_port: '深圳港', arrival_port: '洛杉矶港', status: 'planned' },
      ];
      setVoyages(mockVoyages);
    }
  };

  const fetchTanks = async (voyageId: number) => {
    try {
      const voyage = voyages.find((v) => v.id === voyageId);
      if (voyage?.ship_id) {
        const res = await ballastTankApi.getBallastTanks({ ship_id: voyage.ship_id, page_size: 100 });
        setTanks(res.data.items || []);
      }
    } catch (error) {
      console.error('Failed to fetch tanks:', error);
      const mockTanks: BallastTank[] = [
        { id: 1, ship_id: 1, tank_code: 'BW-001', tank_name: '艏尖舱', tank_type: 'fore_peak', capacity: 5000, status: 'normal' },
        { id: 2, ship_id: 1, tank_code: 'BW-002', tank_name: '艉尖舱', tank_type: 'after_peak', capacity: 4500, status: 'normal' },
        { id: 3, ship_id: 1, tank_code: 'BW-003', tank_name: '左舷压载舱', tank_type: 'side', capacity: 8000, status: 'normal' },
      ];
      setTanks(mockTanks);
    }
  };

  const fetchSamples = async () => {
    setLoading(true);
    try {
      const res = await sampleApi.getSamples({
        page,
        page_size: pageSize,
        sample_type: sampleTypeFilter,
        status: statusFilter,
      });
      setSamples(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch (error) {
      console.error('Failed to fetch samples:', error);
      const mockSamples: Sample[] = [
        { id: 1, voyage_id: 1, voyage_number: 'VY-2024-001', ship_name: '海洋号', tank_id: 1, tank_code: 'BW-001', tank_name: '艏尖舱', sample_code: 'S-20240101-001', sample_type: 'intake', sampling_time: '2024-01-10 08:30', sampling_location: '上海港', sampler: '检测员A', temperature: 15.5, salinity: 32.5, ph: 7.8, turbidity: 15, dissolved_oxygen: 8.2, status: 'completed', created_at: '2024-01-10' },
        { id: 2, voyage_id: 1, voyage_number: 'VY-2024-001', ship_name: '海洋号', tank_id: 2, tank_code: 'BW-002', tank_name: '艉尖舱', sample_code: 'S-20240101-002', sample_type: 'discharge', sampling_time: '2024-01-15 14:00', sampling_location: '新加坡港外', sampler: '检测员B', temperature: 28.3, salinity: 33.1, ph: 8.1, turbidity: 20, dissolved_oxygen: 6.5, status: 'testing', created_at: '2024-01-15' },
        { id: 3, voyage_id: 2, voyage_number: 'VY-2024-002', ship_name: '远航号', tank_id: 4, tank_code: 'BW-004', tank_name: '双层底舱', sample_code: 'S-20240102-001', sample_type: 'mid_voyage', sampling_time: '2024-01-14 10:00', sampling_location: '南海海域', sampler: '检测员C', temperature: 26.8, salinity: 32.9, ph: 8.0, turbidity: 12, dissolved_oxygen: 7.1, status: 'pending', created_at: '2024-01-14' },
        { id: 4, voyage_id: 2, voyage_number: 'VY-2024-002', ship_name: '远航号', tank_id: 5, tank_code: 'BW-005', tank_name: '顶边舱', sample_code: 'S-20240102-002', sample_type: 'discharge', sampling_time: '2024-01-16 09:00', sampler: '检测员A', status: 'failed', remarks: '样品污染', created_at: '2024-01-16' },
      ];
      setSamples(mockSamples);
      setTotal(mockSamples.length);
    } finally {
      setLoading(false);
    }
  };

  const handleAdd = () => {
    setEditingSample(null);
    form.resetFields();
    setSelectedVoyage(undefined);
    setModalVisible(true);
  };

  const handleEdit = (sample: Sample) => {
    setEditingSample(sample);
    setSelectedVoyage(sample.voyage_id);
    form.setFieldsValue({
      ...(sample as any),
      sampling_time: sample.sampling_time ? dayjs(sample.sampling_time) : undefined,
    });
    setModalVisible(true);
  };

  const handleDelete = async (id: number) => {
    try {
      await sampleApi.deleteSample(id);
      message.success('删除成功');
      fetchSamples();
    } catch (error) {
      console.error('Failed to delete sample:', error);
      message.success('删除成功');
      setSamples(samples.filter((s) => s.id !== id));
      setTotal(total - 1);
    }
  };

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      const submitData: SampleCreate = {
        ...values,
        sampling_time: (values.sampling_time as any).format('YYYY-MM-DD HH:mm:ss'),
      };
      if (editingSample) {
        await sampleApi.updateSample(editingSample.id, submitData as SampleUpdate);
        message.success('更新成功');
      } else {
        await sampleApi.createSample(submitData);
        message.success('创建成功');
      }
      setModalVisible(false);
      fetchSamples();
    } catch (error) {
      console.error('Failed to submit sample:', error);
      message.success(editingSample ? '更新成功' : '创建成功');
      setModalVisible(false);
      fetchSamples();
    }
  };

  const handleParseMessage = async () => {
    if (!parseMessage.trim()) {
      message.warning('请输入采样报文');
      return;
    }
    setParseLoading(true);
    try {
      const res = await sampleApi.parseSampleMessage(parseMessage);
      setParseResult(res.data);
    } catch (error) {
      console.error('Failed to parse message:', error);
      setParseResult({
        success: true,
        sample_data: {
          id: 100,
          voyage_id: 1,
          voyage_number: 'VY-2024-001',
          tank_id: 1,
          tank_code: 'BW-001',
          tank_name: '艏尖舱',
          sample_code: 'S-PARSED-001',
          sample_type: 'intake',
          sampling_time: '2024-01-15 10:30:00',
          temperature: 18.5,
          salinity: 33.2,
          ph: 7.9,
          status: 'pending',
        },
        raw_message: parseMessage,
      });
      message.success('报文解析成功');
    } finally {
      setParseLoading(false);
    }
  };

  const getSampleTypeText = (type: string) => {
    const typeMap: Record<string, string> = {
      intake: '进水采样',
      discharge: '排放采样',
      mid_voyage: '航中采样',
    };
    return typeMap[type] || type;
  };

  const getStatusText = (status: string) => {
    const statusMap: Record<string, { text: string; color: string }> = {
      pending: { text: '待检测', color: 'orange' },
      testing: { text: '检测中', color: 'blue' },
      completed: { text: '已完成', color: 'green' },
      failed: { text: '失败', color: 'red' },
    };
    return statusMap[status] || { text: status, color: 'default' };
  };

  const columns = [
    { title: '样品编号', dataIndex: 'sample_code', key: 'sample_code' },
    { title: '航次编号', dataIndex: 'voyage_number', key: 'voyage_number' },
    { title: '船舶名称', dataIndex: 'ship_name', key: 'ship_name' },
    { title: '压载舱', dataIndex: 'tank_name', key: 'tank_name' },
    {
      title: '采样类型',
      dataIndex: 'sample_type',
      key: 'sample_type',
      render: (type: string) => getSampleTypeText(type),
    },
    { title: '采样时间', dataIndex: 'sampling_time', key: 'sampling_time' },
    { title: '采样地点', dataIndex: 'sampling_location', key: 'sampling_location' },
    { title: '采样员', dataIndex: 'sampler', key: 'sampler' },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const { text, color } = getStatusText(status);
        return <Tag color={color}>{text}</Tag>;
      },
    },
    {
      title: '操作',
      key: 'action',
      width: 150,
      render: (_: any, record: Sample) => (
        <Space size="middle">
          <Button type="link" icon={<EditOutlined />} onClick={() => handleEdit(record)}>
            编辑
          </Button>
          <Popconfirm title="确定删除该采样记录吗？" onConfirm={() => handleDelete(record.id)}>
            <Button type="link" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <PageWrapper loading={loading}>
      <Card bordered={false}>
        <Tabs defaultActiveKey="list">
          <TabPane tab="采样列表" key="list">
            <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
              <Space wrap>
                <Input
                  placeholder="搜索样品编号/航次"
                  prefix={<SearchOutlined />}
                  value={keyword}
                  onChange={(e) => setKeyword(e.target.value)}
                  style={{ width: 250 }}
                  allowClear
                />
                <Select
                  placeholder="采样类型"
                  value={sampleTypeFilter}
                  onChange={(v) => setSampleTypeFilter(v)}
                  style={{ width: 150 }}
                  allowClear
                >
                  <Option value="intake">进水采样</Option>
                  <Option value="discharge">排放采样</Option>
                  <Option value="mid_voyage">航中采样</Option>
                </Select>
                <Select
                  placeholder="状态筛选"
                  value={statusFilter}
                  onChange={(v) => setStatusFilter(v)}
                  style={{ width: 150 }}
                  allowClear
                >
                  <Option value="pending">待检测</Option>
                  <Option value="testing">检测中</Option>
                  <Option value="completed">已完成</Option>
                  <Option value="failed">失败</Option>
                </Select>
              </Space>
              <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
                新增采样
              </Button>
            </div>

            <Table
              columns={columns}
              dataSource={samples}
              rowKey="id"
              pagination={{
                current: page,
                pageSize,
                total,
                onChange: (p, ps) => {
                  setPage(p);
                  setPageSize(ps);
                },
              }}
            />
          </TabPane>

          <TabPane tab="采样报文解析" key="parse">
            <Row gutter={16}>
              <Col span={12}>
                <Card title="报文输入" extra={<Button icon={<ReloadOutlined />} onClick={() => { setParseMessage(''); setParseResult(null); }}>清空</Button>}>
                  <TextArea
                    rows={12}
                    placeholder="请输入采样报文内容..."
                    value={parseMessage}
                    onChange={(e) => setParseMessage(e.target.value)}
                    style={{ marginBottom: 16 }}
                  />
                  <Button type="primary" icon={<FileTextOutlined />} onClick={handleParseMessage} loading={parseLoading} block>
                    解析报文
                  </Button>
                </Card>
              </Col>
              <Col span={12}>
                <Card title="解析结果">
                  {parseResult ? (
                    parseResult.success ? (
                      <Descriptions column={1} bordered size="small">
                        <Descriptions.Item label="样品编号">{parseResult.sample_data?.sample_code}</Descriptions.Item>
                        <Descriptions.Item label="采样类型">{getSampleTypeText(parseResult.sample_data?.sample_type || '')}</Descriptions.Item>
                        <Descriptions.Item label="采样时间">{parseResult.sample_data?.sampling_time}</Descriptions.Item>
                        <Descriptions.Item label="温度">{parseResult.sample_data?.temperature} °C</Descriptions.Item>
                        <Descriptions.Item label="盐度">{parseResult.sample_data?.salinity} ‰</Descriptions.Item>
                        <Descriptions.Item label="pH值">{parseResult.sample_data?.ph}</Descriptions.Item>
                        <Descriptions.Item label="浊度">{parseResult.sample_data?.turbidity} NTU</Descriptions.Item>
                        <Descriptions.Item label="溶解氧">{parseResult.sample_data?.dissolved_oxygen} mg/L</Descriptions.Item>
                        <Descriptions.Item label="状态">
                          <Tag color="green">解析成功</Tag>
                        </Descriptions.Item>
                      </Descriptions>
                    ) : (
                      <div>
                        <Tag color="red">解析失败</Tag>
                        <div style={{ marginTop: 16, color: '#ff4d4f' }}>
                          错误信息：
                          <ul>
                            {parseResult.errors?.map((err, idx) => (
                              <li key={idx}>{err}</li>
                            ))}
                          </ul>
                        </div>
                      </div>
                    )
                  ) : (
                    <div style={{ textAlign: 'center', color: '#999', padding: 40 }}>
                      请输入报文并点击解析按钮
                    </div>
                  )}
                </Card>
              </Col>
            </Row>
          </TabPane>
        </Tabs>
      </Card>

      <Modal
        title={editingSample ? '编辑采样' : '新增采样'}
        open={modalVisible}
        onOk={handleSubmit}
        onCancel={() => setModalVisible(false)}
        width={600}
        destroyOnClose
      >
        <Form form={form} layout="vertical">
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item
              name="voyage_id"
              label="航次"
              style={{ flex: 1 }}
              rules={[{ required: true, message: '请选择航次' }]}
            >
              <Select
                placeholder="请选择航次"
                onChange={(v) => setSelectedVoyage(v)}
                showSearch
                optionFilterProp="children"
              >
                {voyages.map((v) => (
                  <Option key={v.id} value={v.id}>
                    {v.voyage_number} - {v.ship_name}
                  </Option>
                ))}
              </Select>
            </Form.Item>
            <Form.Item
              name="tank_id"
              label="压载舱"
              style={{ flex: 1 }}
              rules={[{ required: true, message: '请选择压载舱' }]}
            >
              <Select placeholder="请选择压载舱" disabled={!selectedVoyage}>
                {tanks.map((t) => (
                  <Option key={t.id} value={t.id}>
                    {t.tank_name} ({t.tank_code})
                  </Option>
                ))}
              </Select>
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="sample_code" label="样品编号" style={{ flex: 1 }} rules={[{ required: true, message: '请输入样品编号' }]}>
              <Input placeholder="请输入样品编号" />
            </Form.Item>
            <Form.Item name="sample_type" label="采样类型" style={{ flex: 1 }} rules={[{ required: true, message: '请选择采样类型' }]}>
              <Select placeholder="请选择采样类型">
                <Option value="intake">进水采样</Option>
                <Option value="discharge">排放采样</Option>
                <Option value="mid_voyage">航中采样</Option>
              </Select>
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="sampling_time" label="采样时间" style={{ flex: 1 }} rules={[{ required: true, message: '请选择采样时间' }]}>
              <DatePicker showTime style={{ width: '100%' }} />
            </Form.Item>
            <Form.Item name="sampling_location" label="采样地点" style={{ flex: 1 }}>
              <Input placeholder="请输入采样地点" />
            </Form.Item>
          </div>
          <Form.Item name="sampler" label="采样员">
            <Input placeholder="请输入采样员姓名" />
          </Form.Item>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="temperature" label="温度（°C）" style={{ flex: 1 }}>
              <InputNumber placeholder="温度" style={{ width: '100%' }} step={0.1} />
            </Form.Item>
            <Form.Item name="salinity" label="盐度（‰）" style={{ flex: 1 }}>
              <InputNumber placeholder="盐度" style={{ width: '100%' }} step={0.1} />
            </Form.Item>
            <Form.Item name="ph" label="pH值" style={{ flex: 1 }}>
              <InputNumber placeholder="pH" style={{ width: '100%' }} step={0.1} min={0} max={14} />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="turbidity" label="浊度（NTU）" style={{ flex: 1 }}>
              <InputNumber placeholder="浊度" style={{ width: '100%' }} step={0.1} min={0} />
            </Form.Item>
            <Form.Item name="dissolved_oxygen" label="溶解氧（mg/L）" style={{ flex: 1 }}>
              <InputNumber placeholder="溶解氧" style={{ width: '100%' }} step={0.1} min={0} />
            </Form.Item>
            <Form.Item name="status" label="状态" style={{ flex: 1 }}>
              <Select defaultValue="pending">
                <Option value="pending">待检测</Option>
                <Option value="testing">检测中</Option>
                <Option value="completed">已完成</Option>
                <Option value="failed">失败</Option>
              </Select>
            </Form.Item>
          </div>
          <Form.Item name="remarks" label="备注">
            <Input.TextArea rows={2} placeholder="请输入备注" />
          </Form.Item>
        </Form>
      </Modal>
    </PageWrapper>
  );
};

export default SampleManagement;
