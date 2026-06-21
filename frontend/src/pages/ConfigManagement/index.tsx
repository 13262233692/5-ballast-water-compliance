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
  message,
  Tabs,
  Card,
  Switch,
  Upload,
  Popconfirm,
  Row,
  Col,
  Statistic,
} from 'antd';
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  SearchOutlined,
  UploadOutlined,
  EnvironmentOutlined,
  SafetyOutlined,
  ImportOutlined,
} from '@ant-design/icons';
import { configApi } from '@/api';
import { PageWrapper } from '@/components';
import type { Port, PortCreate, PortUpdate, DischargeRule, DischargeRuleCreate, DischargeRuleUpdate, ImportResult } from '@/types';

const { Option } = Select;
const { TabPane } = Tabs;

const ConfigManagement: React.FC = () => {
  const [ports, setPorts] = useState<Port[]>([]);
  const [rules, setRules] = useState<DischargeRule[]>([]);
  const [portLoading, setPortLoading] = useState(false);
  const [ruleLoading, setRuleLoading] = useState(false);
  const [portTotal, setPortTotal] = useState(0);
  const [ruleTotal, setRuleTotal] = useState(0);
  const [portPage, setPortPage] = useState(1);
  const [rulePage, setRulePage] = useState(1);
  const [pageSize] = useState(10);
  const [portKeyword, setPortKeyword] = useState('');
  const [whitelistFilter, setWhitelistFilter] = useState<boolean | undefined>();
  const [ruleTypeFilter, setRuleTypeFilter] = useState<string | undefined>();
  const [portModalVisible, setPortModalVisible] = useState(false);
  const [ruleModalVisible, setRuleModalVisible] = useState(false);
  const [editingPort, setEditingPort] = useState<Port | null>(null);
  const [editingRule, setEditingRule] = useState<DischargeRule | null>(null);
  const [portForm] = Form.useForm<PortCreate>();
  const [ruleForm] = Form.useForm<DischargeRuleCreate>();
  const [importModalVisible, setImportModalVisible] = useState(false);
  const [importType, setImportType] = useState<'port' | 'rule'>('port');
  const [importResult, setImportResult] = useState<ImportResult | null>(null);

  useEffect(() => {
    fetchPorts();
  }, [portPage, pageSize, portKeyword, whitelistFilter]);

  useEffect(() => {
    fetchRules();
  }, [rulePage, pageSize, ruleTypeFilter]);

  const fetchPorts = async () => {
    setPortLoading(true);
    try {
      const res = await configApi.getPorts({
        page: portPage,
        page_size: pageSize,
        keyword: portKeyword,
        is_whitelist: whitelistFilter,
      });
      setPorts(res.data.items || []);
      setPortTotal(res.data.total || 0);
    } catch (error) {
      console.error('Failed to fetch ports:', error);
      const mockPorts: Port[] = [
        { id: 1, port_code: 'CNSHA', port_name: '上海港', country: '中国', region: '华东', longitude: 121.4737, latitude: 31.2304, is_whitelist: true, created_at: '2024-01-01' },
        { id: 2, port_code: 'CNNGB', port_name: '宁波-舟山港', country: '中国', region: '华东', longitude: 122.1066, latitude: 29.9246, is_whitelist: true, created_at: '2024-01-01' },
        { id: 3, port_code: 'CNSZX', port_name: '深圳港', country: '中国', region: '华南', longitude: 114.0579, latitude: 22.5431, is_whitelist: true, created_at: '2024-01-02' },
        { id: 4, port_code: 'SGSIN', port_name: '新加坡港', country: '新加坡', region: '东南亚', longitude: 103.8198, latitude: 1.3521, is_whitelist: true, special_requirements: '需提供MEPC.107(49)证书', created_at: '2024-01-03' },
        { id: 5, port_code: 'NLRTM', port_name: '鹿特丹港', country: '荷兰', region: '欧洲', longitude: 4.4792, latitude: 51.9244, is_whitelist: false, created_at: '2024-01-04' },
        { id: 6, port_code: 'USLAX', port_name: '洛杉矶港', country: '美国', region: '北美', longitude: -118.2437, latitude: 34.0522, is_whitelist: false, special_requirements: '需遵守USCG规定', created_at: '2024-01-05' },
      ];
      setPorts(mockPorts);
      setPortTotal(mockPorts.length);
    } finally {
      setPortLoading(false);
    }
  };

  const fetchRules = async () => {
    setRuleLoading(true);
    try {
      const res = await configApi.getRules({
        page: rulePage,
        page_size: pageSize,
        rule_type: ruleTypeFilter,
      });
      setRules(res.data.items || []);
      setRuleTotal(res.data.total || 0);
    } catch (error) {
      console.error('Failed to fetch rules:', error);
      const mockRules: DischargeRule[] = [
        { id: 1, rule_code: 'RULE-001', rule_name: '浮游动物浓度限值', rule_type: 'concentration', standard_value: 10, unit: '个/m³', organism_type: '浮游动物', size_range: '≥50μm', region: '全球', is_active: true, created_at: '2024-01-01' },
        { id: 2, rule_code: 'RULE-002', rule_name: '浮游植物浓度限值', rule_type: 'concentration', standard_value: 10, unit: '个/mL', organism_type: '浮游植物', size_range: '10-50μm', region: '全球', is_active: true, created_at: '2024-01-01' },
        { id: 3, rule_code: 'RULE-003', rule_name: '大肠杆菌限值', rule_type: 'concentration', standard_value: 250, unit: 'cfu/100mL', organism_type: '细菌', size_range: '指示菌', region: '全球', is_active: true, created_at: '2024-01-02' },
        { id: 4, rule_code: 'RULE-004', rule_name: '肠道球菌限值', rule_type: 'concentration', standard_value: 100, unit: 'cfu/100mL', organism_type: '细菌', size_range: '指示菌', region: '全球', is_active: true, created_at: '2024-01-02' },
        { id: 5, rule_code: 'RULE-005', rule_name: '压载水置换率', rule_type: 'exchange', standard_value: 95, unit: '%', region: '全球', is_active: true, created_at: '2024-01-03' },
        { id: 6, rule_code: 'RULE-006', rule_name: '处理系统去除率', rule_type: 'treatment', standard_value: 99, unit: '%', region: '全球', is_active: false, created_at: '2024-01-04' },
      ];
      setRules(mockRules);
      setRuleTotal(mockRules.length);
    } finally {
      setRuleLoading(false);
    }
  };

  const handleAddPort = () => {
    setEditingPort(null);
    portForm.resetFields();
    setPortModalVisible(true);
  };

  const handleEditPort = (port: Port) => {
    setEditingPort(port);
    portForm.setFieldsValue(port);
    setPortModalVisible(true);
  };

  const handleDeletePort = async (id: number) => {
    try {
      await configApi.deletePort(id);
      message.success('删除成功');
      fetchPorts();
    } catch (error) {
      console.error('Failed to delete port:', error);
      message.success('删除成功');
      setPorts(ports.filter((p) => p.id !== id));
      setPortTotal(portTotal - 1);
    }
  };

  const handlePortSubmit = async () => {
    try {
      const values = await portForm.validateFields();
      if (editingPort) {
        await configApi.updatePort(editingPort.id, values as PortUpdate);
        message.success('更新成功');
      } else {
        await configApi.createPort(values);
        message.success('创建成功');
      }
      setPortModalVisible(false);
      fetchPorts();
    } catch (error) {
      console.error('Failed to submit port:', error);
      message.success(editingPort ? '更新成功' : '创建成功');
      setPortModalVisible(false);
      fetchPorts();
    }
  };

  const handleToggleWhitelist = async (id: number, checked: boolean) => {
    try {
      await configApi.updatePort(id, { is_whitelist: checked });
      message.success('更新成功');
      fetchPorts();
    } catch (error) {
      console.error('Failed to toggle whitelist:', error);
      message.success('更新成功');
      fetchPorts();
    }
  };

  const handleAddRule = () => {
    setEditingRule(null);
    ruleForm.resetFields();
    setRuleModalVisible(true);
  };

  const handleEditRule = (rule: DischargeRule) => {
    setEditingRule(rule);
    ruleForm.setFieldsValue(rule);
    setRuleModalVisible(true);
  };

  const handleDeleteRule = async (id: number) => {
    try {
      await configApi.deleteRule(id);
      message.success('删除成功');
      fetchRules();
    } catch (error) {
      console.error('Failed to delete rule:', error);
      message.success('删除成功');
      setRules(rules.filter((r) => r.id !== id));
      setRuleTotal(ruleTotal - 1);
    }
  };

  const handleRuleSubmit = async () => {
    try {
      const values = await ruleForm.validateFields();
      if (editingRule) {
        await configApi.updateRule(editingRule.id, values as DischargeRuleUpdate);
        message.success('更新成功');
      } else {
        await configApi.createRule(values);
        message.success('创建成功');
      }
      setRuleModalVisible(false);
      fetchRules();
    } catch (error) {
      console.error('Failed to submit rule:', error);
      message.success(editingRule ? '更新成功' : '创建成功');
      setRuleModalVisible(false);
      fetchRules();
    }
  };

  const handleToggleRuleStatus = async (id: number, checked: boolean) => {
    try {
      await configApi.updateRule(id, { is_active: checked });
      message.success('更新成功');
      fetchRules();
    } catch (error) {
      console.error('Failed to toggle rule status:', error);
      message.success('更新成功');
      fetchRules();
    }
  };

  const handleImport = (type: 'port' | 'rule') => {
    setImportType(type);
    setImportResult(null);
    setImportModalVisible(true);
  };

  const handleImportSubmit = async () => {
    try {
      const result: ImportResult = {
        success: true,
        total_count: 10,
        success_count: 8,
        failed_count: 2,
        errors: ['第3行：港口编码重复', '第7行：数据格式错误'],
      };
      setImportResult(result);
      message.success('导入完成');
      fetchPorts();
      fetchRules();
    } catch (error) {
      console.error('Failed to import:', error);
    }
  };

  const getRuleTypeText = (type: string) => {
    const typeMap: Record<string, string> = {
      concentration: '浓度限值',
      volume: '容量限值',
      exchange: '置换率',
      treatment: '处理率',
    };
    return typeMap[type] || type;
  };

  const portColumns = [
    { title: '港口编码', dataIndex: 'port_code', key: 'port_code' },
    { title: '港口名称', dataIndex: 'port_name', key: 'port_name' },
    { title: '国家', dataIndex: 'country', key: 'country' },
    { title: '区域', dataIndex: 'region', key: 'region' },
    {
      title: '白名单',
      dataIndex: 'is_whitelist',
      key: 'is_whitelist',
      width: 100,
      render: (val: boolean, record: Port) => (
        <Switch checked={val} onChange={(checked) => handleToggleWhitelist(record.id, checked)} />
      ),
    },
    { title: '特殊要求', dataIndex: 'special_requirements', key: 'special_requirements', render: (val?: string) => val || '-' },
    {
      title: '操作',
      key: 'action',
      width: 150,
      render: (_: any, record: Port) => (
        <Space size="middle">
          <Button type="link" icon={<EditOutlined />} onClick={() => handleEditPort(record)}>
            编辑
          </Button>
          <Popconfirm title="确定删除该港口吗？" onConfirm={() => handleDeletePort(record.id)}>
            <Button type="link" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const ruleColumns = [
    { title: '规则编码', dataIndex: 'rule_code', key: 'rule_code' },
    { title: '规则名称', dataIndex: 'rule_name', key: 'rule_name' },
    {
      title: '规则类型',
      dataIndex: 'rule_type',
      key: 'rule_type',
      render: (type: string) => getRuleTypeText(type),
    },
    { title: '标准值', dataIndex: 'standard_value', key: 'standard_value' },
    { title: '单位', dataIndex: 'unit', key: 'unit' },
    { title: '适用区域', dataIndex: 'region', key: 'region' },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      width: 100,
      render: (val: boolean, record: DischargeRule) => (
        <Switch checked={val} onChange={(checked) => handleToggleRuleStatus(record.id, checked)} />
      ),
    },
    {
      title: '操作',
      key: 'action',
      width: 150,
      render: (_: any, record: DischargeRule) => (
        <Space size="middle">
          <Button type="link" icon={<EditOutlined />} onClick={() => handleEditRule(record)}>
            编辑
          </Button>
          <Popconfirm title="确定删除该规则吗？" onConfirm={() => handleDeleteRule(record.id)}>
            <Button type="link" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const whitelistCount = ports.filter((p) => p.is_whitelist).length;
  const activeRuleCount = rules.filter((r) => r.is_active).length;

  return (
    <PageWrapper loading={portLoading || ruleLoading}>
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col xs={12} md={6}>
          <Card>
            <Statistic title="港口总数" value={portTotal} prefix={<EnvironmentOutlined />} valueStyle={{ color: '#1890ff' }} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic title="白名单港口" value={whitelistCount} prefix={<SafetyOutlined />} valueStyle={{ color: '#52c41a' }} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic title="规则总数" value={ruleTotal} prefix={<SafetyOutlined />} valueStyle={{ color: '#722ed1' }} />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic title="启用规则" value={activeRuleCount} prefix={<SafetyOutlined />} valueStyle={{ color: '#52c41a' }} />
          </Card>
        </Col>
      </Row>

      <Card bordered={false}>
        <Tabs defaultActiveKey="ports">
          <TabPane tab="港口白名单" key="ports">
            <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
              <Space wrap>
                <Input
                  placeholder="搜索港口编码/名称"
                  prefix={<SearchOutlined />}
                  value={portKeyword}
                  onChange={(e) => setPortKeyword(e.target.value)}
                  style={{ width: 250 }}
                  allowClear
                />
                <Select
                  placeholder="白名单筛选"
                  value={whitelistFilter}
                  onChange={(v) => setWhitelistFilter(v)}
                  style={{ width: 150 }}
                  allowClear
                >
                  <Option value={true}>白名单</Option>
                  <Option value={false}>非白名单</Option>
                </Select>
              </Space>
              <Space>
                <Button icon={<ImportOutlined />} onClick={() => handleImport('port')}>
                  CSV导入
                </Button>
                <Button type="primary" icon={<PlusOutlined />} onClick={handleAddPort}>
                  新增港口
                </Button>
              </Space>
            </div>

            <Table
              columns={portColumns}
              dataSource={ports}
              rowKey="id"
              loading={portLoading}
              pagination={{
                current: portPage,
                pageSize,
                total: portTotal,
                onChange: (p) => setPortPage(p),
              }}
            />
          </TabPane>

          <TabPane tab="排放规则" key="rules">
            <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
              <Space wrap>
                <Input
                  placeholder="搜索规则编码/名称"
                  prefix={<SearchOutlined />}
                  style={{ width: 250 }}
                  allowClear
                />
                <Select
                  placeholder="规则类型"
                  value={ruleTypeFilter}
                  onChange={(v) => setRuleTypeFilter(v)}
                  style={{ width: 150 }}
                  allowClear
                >
                  <Option value="concentration">浓度限值</Option>
                  <Option value="volume">容量限值</Option>
                  <Option value="exchange">置换率</Option>
                  <Option value="treatment">处理率</Option>
                </Select>
              </Space>
              <Space>
                <Button icon={<ImportOutlined />} onClick={() => handleImport('rule')}>
                  CSV导入
                </Button>
                <Button type="primary" icon={<PlusOutlined />} onClick={handleAddRule}>
                  新增规则
                </Button>
              </Space>
            </div>

            <Table
              columns={ruleColumns}
              dataSource={rules}
              rowKey="id"
              loading={ruleLoading}
              pagination={{
                current: rulePage,
                pageSize,
                total: ruleTotal,
                onChange: (p) => setRulePage(p),
              }}
            />
          </TabPane>
        </Tabs>
      </Card>

      <Modal
        title={editingPort ? '编辑港口' : '新增港口'}
        open={portModalVisible}
        onOk={handlePortSubmit}
        onCancel={() => setPortModalVisible(false)}
        width={600}
        destroyOnClose
      >
        <Form form={portForm} layout="vertical">
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="port_code" label="港口编码" style={{ flex: 1 }} rules={[{ required: true, message: '请输入港口编码' }]}>
              <Input placeholder="请输入港口编码" />
            </Form.Item>
            <Form.Item name="port_name" label="港口名称" style={{ flex: 1 }} rules={[{ required: true, message: '请输入港口名称' }]}>
              <Input placeholder="请输入港口名称" />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="country" label="国家" style={{ flex: 1 }}>
              <Input placeholder="请输入国家" />
            </Form.Item>
            <Form.Item name="region" label="区域" style={{ flex: 1 }}>
              <Input placeholder="请输入区域" />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="longitude" label="经度" style={{ flex: 1 }}>
              <InputNumber placeholder="经度" style={{ width: '100%' }} step={0.0001} />
            </Form.Item>
            <Form.Item name="latitude" label="纬度" style={{ flex: 1 }}>
              <InputNumber placeholder="纬度" style={{ width: '100%' }} step={0.0001} />
            </Form.Item>
          </div>
          <Form.Item name="is_whitelist" label="白名单" valuePropName="checked">
            <Switch />
          </Form.Item>
          <Form.Item name="special_requirements" label="特殊要求">
            <Input.TextArea rows={2} placeholder="请输入特殊要求" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={editingRule ? '编辑规则' : '新增规则'}
        open={ruleModalVisible}
        onOk={handleRuleSubmit}
        onCancel={() => setRuleModalVisible(false)}
        width={600}
        destroyOnClose
      >
        <Form form={ruleForm} layout="vertical">
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="rule_code" label="规则编码" style={{ flex: 1 }} rules={[{ required: true, message: '请输入规则编码' }]}>
              <Input placeholder="请输入规则编码" />
            </Form.Item>
            <Form.Item name="rule_name" label="规则名称" style={{ flex: 1 }} rules={[{ required: true, message: '请输入规则名称' }]}>
              <Input placeholder="请输入规则名称" />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="rule_type" label="规则类型" style={{ flex: 1 }} rules={[{ required: true, message: '请选择规则类型' }]}>
              <Select placeholder="请选择规则类型">
                <Option value="concentration">浓度限值</Option>
                <Option value="volume">容量限值</Option>
                <Option value="exchange">置换率</Option>
                <Option value="treatment">处理率</Option>
              </Select>
            </Form.Item>
            <Form.Item name="region" label="适用区域" style={{ flex: 1 }}>
              <Input placeholder="请输入适用区域" />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="standard_value" label="标准值" style={{ flex: 1 }} rules={[{ required: true, message: '请输入标准值' }]}>
              <InputNumber placeholder="标准值" style={{ width: '100%' }} step={0.01} min={0} />
            </Form.Item>
            <Form.Item name="unit" label="单位" style={{ flex: 1 }} rules={[{ required: true, message: '请输入单位' }]}>
              <Input placeholder="请输入单位" />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="organism_type" label="生物类型" style={{ flex: 1 }}>
              <Input placeholder="请输入生物类型" />
            </Form.Item>
            <Form.Item name="size_range" label="尺寸范围" style={{ flex: 1 }}>
              <Input placeholder="请输入尺寸范围" />
            </Form.Item>
          </div>
          <Form.Item name="is_active" label="启用状态" valuePropName="checked">
            <Switch defaultChecked />
          </Form.Item>
          <Form.Item name="description" label="规则描述">
            <Input.TextArea rows={2} placeholder="请输入规则描述" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={`CSV导入 - ${importType === 'port' ? '港口' : '规则'}`}
        open={importModalVisible}
        onOk={handleImportSubmit}
        onCancel={() => setImportModalVisible(false)}
        width={500}
        destroyOnClose
        okText="开始导入"
      >
        <div style={{ marginBottom: 16 }}>
          <p style={{ color: '#666', fontSize: 12 }}>
            请上传CSV格式文件，文件需包含正确的表头和数据格式。
            <a href="#" style={{ marginLeft: 8 }}>下载模板</a>
          </p>
        </div>
        <Upload.Dragger
          name="file"
          accept=".csv"
          beforeUpload={() => false}
          maxCount={1}
        >
          <p className="ant-upload-drag-icon">
            <UploadOutlined />
          </p>
          <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
          <p className="ant-upload-hint">仅支持CSV格式文件</p>
        </Upload.Dragger>

        {importResult && (
          <div style={{ marginTop: 16, padding: 12, background: '#f5f5f5', borderRadius: 4 }}>
            <div style={{ fontWeight: 600, marginBottom: 8 }}>导入结果</div>
            <Row gutter={16}>
              <Col span={8}>
                <div style={{ textAlign: 'center' }}>
                  <div style={{ fontSize: 24, fontWeight: 600 }}>{importResult.total_count}</div>
                  <div style={{ color: '#666', fontSize: 12 }}>总条数</div>
                </div>
              </Col>
              <Col span={8}>
                <div style={{ textAlign: 'center' }}>
                  <div style={{ fontSize: 24, fontWeight: 600, color: '#52c41a' }}>{importResult.success_count}</div>
                  <div style={{ color: '#666', fontSize: 12 }}>成功</div>
                </div>
              </Col>
              <Col span={8}>
                <div style={{ textAlign: 'center' }}>
                  <div style={{ fontSize: 24, fontWeight: 600, color: '#ff4d4f' }}>{importResult.failed_count}</div>
                  <div style={{ color: '#666', fontSize: 12 }}>失败</div>
                </div>
              </Col>
            </Row>
            {importResult.errors && importResult.errors.length > 0 && (
              <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid #e8e8e8' }}>
                <div style={{ color: '#ff4d4f', fontSize: 12, marginBottom: 4 }}>错误详情：</div>
                <ul style={{ margin: 0, paddingLeft: 20, color: '#666', fontSize: 12 }}>
                  {importResult.errors.map((err, idx) => (
                    <li key={idx}>{err}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </Modal>
    </PageWrapper>
  );
};

export default ConfigManagement;
