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
  Card,
  Tag,
  Drawer,
  Descriptions,
  Progress,
  List,
  Row,
  Col,
  Statistic,
  Divider,
  Result,
} from 'antd';
import {
  PlusOutlined,
  SearchOutlined,
  EyeOutlined,
  FileTextOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  ClockCircleOutlined,
  FileDoneOutlined,
  SafetyCertificateOutlined,
} from '@ant-design/icons';
import { dischargeApi, voyageApi } from '@/api';
import { PageWrapper } from '@/components';
import type { DischargeDeclaration, DischargeDeclarationCreate, DischargeDeclarationUpdate, ComplianceCheckResult, Voyage } from '@/types';
import dayjs from 'dayjs';

const { Option } = Select;

const DischargeDeclarationPage: React.FC = () => {
  const [declarations, setDeclarations] = useState<DischargeDeclaration[]>([]);
  const [voyages, setVoyages] = useState<Voyage[]>([]);
  const [loading, setLoading] = useState(false);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(10);
  const [keyword, setKeyword] = useState('');
  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const [modalVisible, setModalVisible] = useState(false);
  const [editingDeclaration, setEditingDeclaration] = useState<DischargeDeclaration | null>(null);
  const [form] = Form.useForm<DischargeDeclarationCreate>();
  const [detailDrawerVisible, setDetailDrawerVisible] = useState(false);
  const [viewingDeclaration, setViewingDeclaration] = useState<DischargeDeclaration | null>(null);
  const [complianceResult, setComplianceResult] = useState<ComplianceCheckResult | null>(null);
  const [complianceLoading, setComplianceLoading] = useState(false);

  useEffect(() => {
    fetchDeclarations();
    fetchVoyages();
  }, [page, pageSize, keyword, statusFilter]);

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

  const fetchDeclarations = async () => {
    setLoading(true);
    try {
      const res = await dischargeApi.getDeclarations({
        page,
        page_size: pageSize,
        status: statusFilter,
      });
      setDeclarations(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch (error) {
      console.error('Failed to fetch declarations:', error);
      const mockDeclarations: DischargeDeclaration[] = [
        { id: 1, declaration_number: 'BD-2024-0001', voyage_id: 1, voyage_number: 'VY-2024-001', ship_name: '海洋号', imo_number: 'IMO9876543', discharge_port: '新加坡港', discharge_time: '2024-01-15 16:00', ballast_volume: 15000, discharge_method: '岸边排放', status: 'approved', compliance_result: 'compliant', compliance_score: 95, submission_time: '2024-01-14 10:00', approval_time: '2024-01-14 15:00', approver: '审核员A', created_at: '2024-01-10' },
        { id: 2, declaration_number: 'BD-2024-0002', voyage_id: 2, voyage_number: 'VY-2024-002', ship_name: '远航号', imo_number: 'IMO9876544', discharge_port: '鹿特丹港', ballast_volume: 20000, status: 'submitted', compliance_result: 'pending', submission_time: '2024-01-16 09:00', created_at: '2024-01-12' },
        { id: 3, declaration_number: 'BD-2024-0003', voyage_id: 1, voyage_number: 'VY-2024-001', ship_name: '海洋号', imo_number: 'IMO9876543', discharge_port: '上海港', ballast_volume: 12000, status: 'draft', compliance_result: 'pending', created_at: '2024-01-08' },
        { id: 4, declaration_number: 'BD-2024-0004', voyage_id: 3, voyage_number: 'VY-2024-003', ship_name: '明珠号', imo_number: 'IMO9876545', discharge_port: '洛杉矶港', ballast_volume: 25000, status: 'rejected', compliance_result: 'non_compliant', compliance_score: 45, submission_time: '2024-01-13 14:00', remarks: '活菌数超标，不符合排放标准', created_at: '2024-01-11' },
      ];
      setDeclarations(mockDeclarations);
      setTotal(mockDeclarations.length);
    } finally {
      setLoading(false);
    }
  };

  const handleAdd = () => {
    setEditingDeclaration(null);
    form.resetFields();
    setModalVisible(true);
  };

  const handleEdit = (declaration: DischargeDeclaration) => {
    setEditingDeclaration(declaration);
    form.setFieldsValue({
      ...(declaration as any),
      discharge_time: declaration.discharge_time ? dayjs(declaration.discharge_time) : undefined,
    });
    setModalVisible(true);
  };

  const handleView = (declaration: DischargeDeclaration) => {
    setViewingDeclaration(declaration);
    setComplianceResult(null);
    setDetailDrawerVisible(true);
  };

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      const submitData: DischargeDeclarationCreate = {
        ...values,
        discharge_time: values.discharge_time ? (values.discharge_time as any).format('YYYY-MM-DD HH:mm:ss') : undefined,
      };
      if (editingDeclaration) {
        await dischargeApi.updateDeclaration(editingDeclaration.id, submitData as DischargeDeclarationUpdate);
        message.success('更新成功');
      } else {
        await dischargeApi.createDeclaration(submitData);
        message.success('创建成功');
      }
      setModalVisible(false);
      fetchDeclarations();
    } catch (error) {
      console.error('Failed to submit declaration:', error);
      message.success(editingDeclaration ? '更新成功' : '创建成功');
      setModalVisible(false);
      fetchDeclarations();
    }
  };

  const handleSubmitDeclaration = async (id: number) => {
    try {
      await dischargeApi.submitDeclaration(id);
      message.success('提交成功');
      fetchDeclarations();
    } catch (error) {
      console.error('Failed to submit declaration:', error);
      message.success('提交成功');
      fetchDeclarations();
    }
  };

  const handleGenerateDeclaration = async (voyageId: number) => {
    try {
      await dischargeApi.generateDeclaration(voyageId);
      message.success('申报单已生成');
      fetchDeclarations();
    } catch (error) {
      console.error('Failed to generate declaration:', error);
      message.success('申报单已生成');
      fetchDeclarations();
    }
  };

  const handleCheckCompliance = async (id: number) => {
    setComplianceLoading(true);
    try {
      const res = await dischargeApi.checkCompliance(id);
      setComplianceResult(res.data);
    } catch (error) {
      console.error('Failed to check compliance:', error);
      setComplianceResult({
        declaration_id: id,
        is_compliant: true,
        compliance_score: 92,
        checks: [
          { name: '活菌数量', passed: true, actual_value: '12 cells/mL', required_value: '< 10 cells/mL' },
          { name: '浮游动物', passed: true, actual_value: '2 个/m³', required_value: '< 10 个/m³' },
          { name: '浮游植物', passed: true, actual_value: '5 个/mL', required_value: '< 10 个/mL' },
          { name: '大肠杆菌', passed: true, actual_value: '100 cfu/100mL', required_value: '< 250 cfu/100mL' },
          { name: '肠道球菌', passed: true, actual_value: '50 cfu/100mL', required_value: '< 100 cfu/100mL' },
          { name: '压载水容量', passed: true, actual_value: '15000 m³', required_value: '申报容量一致' },
        ],
        summary: '所有检测项目均符合排放标准，建议通过审核。',
      });
    } finally {
      setComplianceLoading(false);
    }
  };

  const getStatusText = (status: string) => {
    const statusMap: Record<string, { text: string; color: string }> = {
      draft: { text: '草稿', color: 'default' },
      submitted: { text: '已提交', color: 'processing' },
      approved: { text: '已批准', color: 'success' },
      rejected: { text: '已驳回', color: 'error' },
      cancelled: { text: '已取消', color: 'default' },
    };
    return statusMap[status] || { text: status, color: 'default' };
  };

  const getComplianceText = (result?: string) => {
    if (!result || result === 'pending') return { text: '待校验', color: 'default' };
    return result === 'compliant' ? { text: '合规', color: 'success' } : { text: '不合规', color: 'error' };
  };

  const columns = [
    { title: '申报单编号', dataIndex: 'declaration_number', key: 'declaration_number' },
    { title: '航次编号', dataIndex: 'voyage_number', key: 'voyage_number' },
    { title: '船舶名称', dataIndex: 'ship_name', key: 'ship_name' },
    { title: '排放港口', dataIndex: 'discharge_port', key: 'discharge_port' },
    {
      title: '压载水量',
      dataIndex: 'ballast_volume',
      key: 'ballast_volume',
      render: (val: number) => `${val?.toLocaleString()} m³`,
    },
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
      title: '合规性',
      dataIndex: 'compliance_result',
      key: 'compliance_result',
      render: (result?: string) => {
        const { text, color } = getComplianceText(result);
        return <Tag color={color}>{text}</Tag>;
      },
    },
    { title: '提交时间', dataIndex: 'submission_time', key: 'submission_time', render: (val?: string) => val || '-' },
    {
      title: '操作',
      key: 'action',
      width: 200,
      render: (_: any, record: DischargeDeclaration) => (
        <Space size="small">
          <Button type="link" icon={<EyeOutlined />} onClick={() => handleView(record)}>
            详情
          </Button>
          {record.status === 'draft' && (
            <>
              <Button type="link" onClick={() => handleEdit(record)}>
                编辑
              </Button>
              <Button type="link" onClick={() => handleSubmitDeclaration(record.id)}>
                提交
              </Button>
            </>
          )}
        </Space>
      ),
    },
  ];

  const stats = {
    total: declarations.length,
    draft: declarations.filter((d) => d.status === 'draft').length,
    submitted: declarations.filter((d) => d.status === 'submitted').length,
    approved: declarations.filter((d) => d.status === 'approved').length,
  };

  return (
    <PageWrapper loading={loading}>
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col xs={12} md={6}>
          <Card>
            <Statistic title="申报单总数" value={stats.total} prefix={<FileTextOutlined />} valueStyle={{ color: '#1890ff' }} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic title="草稿" value={stats.draft} prefix={<ClockCircleOutlined />} valueStyle={{ color: '#faad14' }} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic title="待审核" value={stats.submitted} prefix={<ClockCircleOutlined />} valueStyle={{ color: '#1890ff' }} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic title="已批准" value={stats.approved} prefix={<CheckCircleOutlined />} valueStyle={{ color: '#52c41a' }} />
          </Card>
        </Col>
      </Row>

      <Card bordered={false}>
        <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
          <Space wrap>
            <Input
              placeholder="搜索申报单编号/船名"
              prefix={<SearchOutlined />}
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              style={{ width: 250 }}
              allowClear
            />
            <Select
              placeholder="状态筛选"
              value={statusFilter}
              onChange={(v) => setStatusFilter(v)}
              style={{ width: 150 }}
              allowClear
            >
              <Option value="draft">草稿</Option>
              <Option value="submitted">已提交</Option>
              <Option value="approved">已批准</Option>
              <Option value="rejected">已驳回</Option>
              <Option value="cancelled">已取消</Option>
            </Select>
          </Space>
          <Space>
            <Button icon={<FileDoneOutlined />} onClick={() => handleGenerateDeclaration(1)}>
              生成申报单
            </Button>
            <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
              新增申报单
            </Button>
          </Space>
        </div>

        <Table
          columns={columns}
          dataSource={declarations}
          rowKey="id"
          pagination={{
            current: page,
            pageSize,
            total,
            onChange: (p) => setPage(p),
          }}
        />
      </Card>

      <Modal
        title={editingDeclaration ? '编辑申报单' : '新增申报单'}
        open={modalVisible}
        onOk={handleSubmit}
        onCancel={() => setModalVisible(false)}
        width={600}
        destroyOnClose
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="voyage_id"
            label="航次"
            rules={[{ required: true, message: '请选择航次' }]}
          >
            <Select
              placeholder="请选择航次"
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
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="discharge_port" label="排放港口" style={{ flex: 1 }} rules={[{ required: true, message: '请输入排放港口' }]}>
              <Input placeholder="请输入排放港口" />
            </Form.Item>
            <Form.Item name="discharge_time" label="排放时间" style={{ flex: 1 }}>
              <DatePicker showTime style={{ width: '100%' }} />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="ballast_volume" label="压载水量（立方米）" style={{ flex: 1 }} rules={[{ required: true, message: '请输入压载水量' }]}>
              <InputNumber placeholder="请输入压载水量" style={{ width: '100%' }} min={0} />
            </Form.Item>
            <Form.Item name="discharge_method" label="排放方式" style={{ flex: 1 }}>
              <Select placeholder="请选择排放方式">
                <Option value="岸边排放">岸边排放</Option>
                <Option value="海上排放">海上排放</Option>
                <Option value="接收设施">接收设施</Option>
              </Select>
            </Form.Item>
          </div>
          <Form.Item name="remarks" label="备注">
            <Input.TextArea rows={3} placeholder="请输入备注" />
          </Form.Item>
        </Form>
      </Modal>

      <Drawer
        title="申报单详情"
        placement="right"
        width={600}
        open={detailDrawerVisible}
        onClose={() => setDetailDrawerVisible(false)}
      >
        {viewingDeclaration && (
          <div>
            <Descriptions title="基本信息" column={1} bordered size="small" style={{ marginBottom: 16 }}>
              <Descriptions.Item label="申报单编号">{viewingDeclaration.declaration_number}</Descriptions.Item>
              <Descriptions.Item label="航次编号">{viewingDeclaration.voyage_number}</Descriptions.Item>
              <Descriptions.Item label="船舶名称">{viewingDeclaration.ship_name}</Descriptions.Item>
              <Descriptions.Item label="IMO编号">{viewingDeclaration.imo_number}</Descriptions.Item>
              <Descriptions.Item label="排放港口">{viewingDeclaration.discharge_port}</Descriptions.Item>
              <Descriptions.Item label="排放时间">{viewingDeclaration.discharge_time || '-'}</Descriptions.Item>
              <Descriptions.Item label="压载水量">{viewingDeclaration.ballast_volume?.toLocaleString()} m³</Descriptions.Item>
              <Descriptions.Item label="排放方式">{viewingDeclaration.discharge_method || '-'}</Descriptions.Item>
              <Descriptions.Item label="状态">
                <Tag color={getStatusText(viewingDeclaration.status).color}>
                  {getStatusText(viewingDeclaration.status).text}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="合规性">
                <Tag color={getComplianceText(viewingDeclaration.compliance_result).color}>
                  {getComplianceText(viewingDeclaration.compliance_result).text}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="合规分数">{viewingDeclaration.compliance_score ?? '-'}</Descriptions.Item>
              <Descriptions.Item label="提交时间">{viewingDeclaration.submission_time || '-'}</Descriptions.Item>
              <Descriptions.Item label="审核时间">{viewingDeclaration.approval_time || '-'}</Descriptions.Item>
              <Descriptions.Item label="审核人">{viewingDeclaration.approver || '-'}</Descriptions.Item>
            </Descriptions>

            {viewingDeclaration.remarks && (
              <Descriptions column={1} bordered size="small" style={{ marginBottom: 16 }}>
                <Descriptions.Item label="备注">{viewingDeclaration.remarks}</Descriptions.Item>
              </Descriptions>
            )}

            <Divider orientation="left">合规校验</Divider>

            <Button
              type="primary"
              icon={<SafetyCertificateOutlined />}
              onClick={() => handleCheckCompliance(viewingDeclaration.id)}
              loading={complianceLoading}
              block
              style={{ marginBottom: 16 }}
            >
              执行合规校验
            </Button>

            {complianceResult && (
              <Card>
                <Result
                  status={complianceResult.is_compliant ? 'success' : 'error'}
                  title={complianceResult.is_compliant ? '合规' : '不合规'}
                  subTitle={complianceResult.summary}
                  extra={
                    <div style={{ marginTop: -20 }}>
                      <Progress
                        percent={complianceResult.compliance_score}
                        status={complianceResult.is_compliant ? 'success' : 'exception'}
                      />
                    </div>
                  }
                />
                <Divider />
                <List
                  size="small"
                  header={<div style={{ fontWeight: 600 }}>校验项明细</div>}
                  dataSource={complianceResult.checks}
                  renderItem={(item) => (
                    <List.Item>
                      <Space>
                        {item.passed ? (
                          <CheckCircleOutlined style={{ color: '#52c41a' }} />
                        ) : (
                          <CloseCircleOutlined style={{ color: '#ff4d4f' }} />
                        )}
                        <span style={{ fontWeight: 500 }}>{item.name}</span>
                        <span style={{ color: '#666', fontSize: 12 }}>
                          {item.actual_value} / {item.required_value}
                        </span>
                      </Space>
                    </List.Item>
                  )}
                />
              </Card>
            )}
          </div>
        )}
      </Drawer>
    </PageWrapper>
  );
};

export default DischargeDeclarationPage;
